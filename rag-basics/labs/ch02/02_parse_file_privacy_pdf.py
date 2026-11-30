# 소스 경로: rag-basics/labs/ch02/02_parse_file_privacy_pdf.py
"""2.2 개인정보 보호 기준 PDF를 Markdown으로 저장합니다."""

from pathlib import Path

from dotenv import load_dotenv
from lab_common import FILE_PRIVACY_PDF, LAB, make_pdf_converter, parse, write_text


def save_pdf_markdown_without_images(input_path: Path, output_path: Path) -> None:
    """PDF를 페이지 번호가 표시된 Markdown 파일 하나로 저장합니다.

    export_to_markdown() 주요 옵션

    페이지와 내보낼 요소
    - page_no                 : 내보낼 페이지 번호입니다. 1부터 시작하며, None이면 전체를 내보냅니다.
    - page_break_placeholder  : 여러 페이지를 한 번에 내보낼 때 넣는 고정 구분자입니다.
                                이 함수는 각 페이지를 따로 내보내고 번호가 담긴 구분자를 붙인 뒤 합칩니다.
    - labels                  : 제목, 표, 그림처럼 내보낼 요소의 종류를 고릅니다.
    - included_content_layers : 본문, 머리글·바닥글 등 내보낼 영역을 고릅니다.
                                기본값은 본문입니다.

    그림과 표
    - image_mode              : 그림을 표시하는 방식입니다. PLACEHOLDER는 위치를 표시하고,
                                EMBEDDED는 그림을 Base64로 포함하며, REFERENCED는 파일을 링크합니다.
    - image_placeholder       : 그림 위치의 표시 문자열입니다. 기본값은 "<!-- image -->"입니다.
    - image_dir               : REFERENCED 모드에서 그림을 저장할 폴더입니다.
    - image_uri_prefix        : 그림 링크에 붙일 접두사입니다. 예를 들어 "images/"를 사용합니다.
    - compact_tables          : True이면 Markdown 표의 열을 맞추기 위한 공백을 줄입니다.
    """
    # 변환 전에 기존 Markdown 파일을 삭제합니다. 파일이 없으면 그대로 진행합니다.
    output_path.unlink(missing_ok=True)
    # 공통 PDF 변환기는 기본 설정으로 표 구조를 분석합니다.
    converter = make_pdf_converter()
    document = parse(converter, input_path)

    """
    1. sorted(document.pages)는 페이지 번호를 1, 2, 3, … 순서로 가져옵니다.
    2. export_to_markdown(page_no=page_no)는 현재 페이지의 본문만 Markdown으로 바꿉니다.
    3.  pages.append(...)는 페이지 번호 주석과 본문을 묶습니다. 예를 들어 2페이지라면 <!-- page: 2 -->가 본문 앞에 붙습니다.
    4. "\n\n".join(pages)는 페이지 사이에 빈 줄을 하나씩 넣어 전체를 문자열 하나로 합칩니다.

        pages = []
        for page_no in sorted(document.pages):
            page_text = document.export_to_markdown(page_no=page_no)
            page_marker = f"<!-- page: {page_no} -->"
            pages.append(f"{page_marker}\n\n{page_text}")

        markdown = "\n\n".join(pages)
    """
    markdown = "\n\n".join(
        f"<!-- page: {page_no} -->\n\n{document.export_to_markdown(page_no=page_no)}"
        for page_no in sorted(document.pages)
    )

    # 임시 파일에 전체 Markdown을 쓴 뒤 최종 출력 경로로 옮깁니다.
    write_text(output_path, markdown)
    print(
        f"텍스트 {len(document.texts)}개, 표 {len(document.tables)}개, "
        f"그림 {len(document.pictures)}개"
    )


if __name__ == "__main__":
    # 변환기를 만들기 전에 .env에서 Docling 실행 설정을 읽습니다.
    load_dotenv()
    output_path = LAB / "outputs" / "FILE_PRIVACY_PDF.md"
    save_pdf_markdown_without_images(FILE_PRIVACY_PDF, output_path)
