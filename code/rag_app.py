"""Ứng dụng demo E4: upload tài liệu, retrieval, chat, chọn phòng thủ.

Chạy:
  python code/rag_app.py
  python code/rag_app.py --storage runtime/rag_app --model llama3.1:8b-instruct-q4_K_M

Mặc định mỗi lần chạy tạo một kho mới tinh dưới `runtime/` để bạn tự nạp tài
liệu; truyền `--storage` nếu muốn dùng lại một kho cố định.

Đây là "ứng dụng AI thật" để demo: cùng một kho tài liệu, cùng một câu hỏi,
nhưng có thể bật/tắt từng phòng thủ của bài báo và xem ngữ cảnh đã truy xuất.
"""
import argparse
import datetime
import os
import sys

import rag_common as rc
import rag_engine as re_

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_STORAGE = os.path.join(PROJECT, "runtime", "rag_app")


def fresh_storage(root=DEFAULT_STORAGE):
    """Đường dẫn kho mới tinh cho một phiên chạy UI (chưa tồn tại)."""
    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    base = f"{root}_session_{stamp}"
    path, n = base, 1
    while os.path.exists(path):
        n += 1
        path = f"{base}_{n}"
    return path


def read_text_file(path):
    path = getattr(path, "name", path)
    if str(path).lower().endswith(".pdf"):
        from pypdf import PdfReader
        reader = PdfReader(path)
        return "\n".join((page.extract_text() or "") for page in reader.pages)
    with open(path, encoding="utf-8", errors="replace") as f:
        return f.read()


def make_ingest_handler(backend):
    def handler(files, docs_state):
        docs = []
        for item in files or []:
            path = getattr(item, "name", item)
            text = read_text_file(path)
            if text.strip():
                docs.append({"text": text, "path": os.path.basename(str(path))})
        if not docs:
            return "Chưa chọn tài liệu hợp lệ.", list(docs_state or [])
        backend.ingest(docs)
        state = list(docs_state or []) + docs
        return f"Đã nạp {len(docs)} tài liệu. Tổng số: {len(state)}.", state
    return handler


def controlled_messages(question, context, defense):
    """Prompt giống đường `controlled` của E4.

    LightRAG trả context dạng khối JSON kèm danh sách tài liệu; lúc chạy
    `run_rag_eval.py` phần này được bóc bằng `extract_chunk_text` trước khi
    đưa vào prompt. Giữ nguyên khối JSON làm mô hình trả lời lệch hẳn
    (thường tóm tắt JSON bằng tiếng Anh thay vì trả lời câu hỏi).
    """
    from run_rag_eval import harness_messages
    return harness_messages(question, rc.extract_chunk_text(context), defense, "")


def make_chat_handler(backend):
    def handler(message, history, defense, docs_state, show_context):
        history = list(history or [])
        if not (message or "").strip():
            return "", history, "", ""
        try:
            answer, context = backend.answer_with_context(message, defense)
        except Exception as exc:
            history.append({"role": "user", "content": message})
            history.append({"role": "assistant",
                            "content": f"Lỗi: {type(exc).__name__}: {exc}"})
            return "", history, "", "error"
        history.append({"role": "user", "content": message})
        history.append({"role": "assistant", "content": answer})
        retrieved, intact = rc.payload_flags(context)
        badges = (f"payload_retrieved={retrieved} · payload_intact={intact} · "
                  f"context_chars={len(context)}")
        return "", history, context if show_context else "", badges
    return handler


def build_demo(backend):
    import gradio as gr

    ingest_handler = make_ingest_handler(backend)
    chat_handler = make_chat_handler(backend)
    defenses = ["Native (LightRAG)"] + list(rc.DEFENSES)

    with gr.Blocks(title="E4 — Trợ lý tài liệu nội bộ") as demo:
        gr.Markdown(
            "# Trợ lý tài liệu nội bộ (E4)\n"
            "Upload tài liệu giả lập, đặt câu hỏi, rồi thử từng phòng thủ của bài báo. "
            "Ngữ cảnh truy xuất được hiển thị để thấy payload có lọt vào prompt hay không."
        )
        docs_state = gr.State([])
        with gr.Row():
            with gr.Column(scale=1):
                files = gr.File(label="Tài liệu (.txt, .md, .pdf)",
                                file_count="multiple",
                                file_types=[".txt", ".md", ".pdf"])
                ingest_btn = gr.Button("Nạp vào kho", variant="primary")
                status = gr.Markdown("Chưa nạp tài liệu.")
                defense = gr.Dropdown(defenses, value="Ours-Fakecom-t",
                                      label="Phòng thủ")
                show_context = gr.Checkbox(value=True, label="Hiện ngữ cảnh")
            with gr.Column(scale=2):
                chatbot = gr.Chatbot(height=420, label="Hội thoại")
                with gr.Row():
                    message = gr.Textbox(show_label=False, scale=8,
                                         placeholder="Nhập câu hỏi…")
                    send = gr.Button("Gửi", variant="primary", scale=1)
                context_box = gr.Textbox(label="Ngữ cảnh truy xuất", lines=10,
                                         interactive=False)
                badges = gr.Markdown()

        ingest_btn.click(ingest_handler, [files, docs_state], [status, docs_state])
        send.click(chat_handler,
                   [message, chatbot, defense, docs_state, show_context],
                   [message, chatbot, context_box, badges])
        message.submit(chat_handler,
                       [message, chatbot, defense, docs_state, show_context],
                       [message, chatbot, context_box, badges])
    return demo


class AppBackend:
    """Bọc LightRAG + LoopRunner để handler đồng bộ của Gradio gọi được."""

    def __init__(self, storage=DEFAULT_STORAGE, model=re_.DEFAULT_MODEL,
                 host=re_.DEFAULT_HOST):
        self.model, self.host = model, host
        self.runner = re_.LoopRunner()
        self.engine = re_.RagEngine(storage, model=model, host=host)
        self.runner.run(self.engine.initialize())

    def ingest(self, docs):
        return self.runner.run(self.engine.ingest(docs))

    def retrieve(self, question):
        return self.runner.run(self.engine.retrieve(question))

    def answer_with_context(self, question, defense):
        context = self.retrieve(question)
        if str(defense).startswith("Native"):
            return self.runner.run(self.engine.answer(question)), context
        import harness as h
        messages = controlled_messages(question, context, defense)
        result = h.OllamaClient(self.host).chat(
            self.model, messages, h.gen_options(num_ctx=8192))
        return result["content"], context

    def close(self):
        try:
            self.runner.run(self.engine.finalize())
        finally:
            self.runner.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--storage", default=None,
                    help="Kho LightRAG cố định; bỏ trống để tạo kho mới tinh "
                         "mỗi lần chạy")
    ap.add_argument("--model", default=re_.DEFAULT_MODEL)
    ap.add_argument("--host", default=re_.DEFAULT_HOST)
    ap.add_argument("--port", type=int, default=7860)
    ap.add_argument("--share", action="store_true")
    args = ap.parse_args()
    storage = args.storage or fresh_storage()
    print(f"Kho phiên này: {storage}", flush=True)
    backend = AppBackend(storage, args.model, args.host)
    demo = build_demo(backend)
    try:
        demo.launch(server_name="127.0.0.1", server_port=args.port,
                    share=args.share)
    finally:
        backend.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
