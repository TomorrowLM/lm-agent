"""可直接运行的 PDF Search 会话问答示例。"""

from demos.pdf_search.service import get_pdf_search_service


def main() -> None:
    service = get_pdf_search_service()
    conversation_id = "demo"

    for question in ("ChatGPT 是什么？", "它有什么好处？"):
        result = service.chat(question, conversation_id)
        print("回答：", result["reply"])
        print("来源：", ", ".join(result["sources"]))


if __name__ == "__main__":
    main()
