# 소스 경로: rag-basics/labs/ch02/04_parse_file_two_column_pdf.py
"""두 단 PDF의 읽기 순서를 확인할 수 있도록 문서를 Markdown으로 저장합니다."""

from pathlib import Path

from dotenv import load_dotenv
from lab_common import FILE_TWO_COLUMN_PDF, LAB, make_pdf_converter, parse, write_text


def save_pdf_markdown_without_images(input_path: Path, output_path: Path) -> None:
    """input_path의 PDF를 읽어 페이지 번호가 표시된 Markdown 파일 하나로 저장합니다.

    output_path는 저장할 Markdown 파일 경로입니다. 같은 경로에 파일이 있으면
    변환 전에 삭제합니다. 변환과 저장이 끝나면 문서 전체에서 추출한 텍스트 요소,
    표, 그림의 개수를 한 줄로 출력합니다.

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
    # missing_ok=True는 첫 실행처럼 출력 파일이 없는 경우에도 변환을 진행하게 합니다.
    output_path.unlink(missing_ok=True)
    # 공통 설정으로 PDF 전체를 파싱합니다. 페이지 내부의 읽기 순서는 Docling이 정합니다.
    # 이미지가 없다..
    converter = make_pdf_converter()
    document = parse(converter, input_path)

    # 각 페이지 앞에 번호를 HTML 주석으로 남긴 뒤, 페이지를 번호순으로 합칩니다.
    # 페이지 번호는 Markdown 원본에서 볼 수 있고 렌더링 화면에서는 숨겨집니다.
    markdown = "\n\n".join(
        f"<!-- page: {page_no} -->\n\n{document.export_to_markdown(page_no=page_no)}"
        for page_no in sorted(document.pages)
    )

    write_text(output_path, markdown)
    print(
        f"텍스트 {len(document.texts)}개, 표 {len(document.tables)}개, "
        f"그림 {len(document.pictures)}개"
    )


if __name__ == "__main__":
    # 변환기를 만들기 전에 .env에서 Docling 실행 환경 설정을 읽습니다.
    load_dotenv()
    output_path = LAB / "outputs" / "FILE_TWO_COLUMN_PDF.md"
    save_pdf_markdown_without_images(FILE_TWO_COLUMN_PDF, output_path)
