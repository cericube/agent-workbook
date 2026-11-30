# 소스 경로: rag-basics/labs/ch02/05_parse_file_complex_pdf.py
"""ISMS-P 인증제도 복합 PDF를 Markdown으로 변환해 표와 그림의 위치를 확인합니다."""

from pathlib import Path

from docling_core.types.doc import ImageRefMode
from dotenv import load_dotenv
from lab_common import FILE_COMPLEX_PDF, LAB, make_pdf_converter, parse, write_text


def save_pdf_markdown_with_images(input_path: Path, output_path: Path) -> None:
    """input_path의 PDF 전체를 페이지 번호가 표시된 Markdown 파일 하나로 저장합니다.

    output_path에 기존 파일이 있으면 변환 전에 삭제합니다. 저장이 끝나면 문서 전체에서
    추출한 텍스트 요소, 표, 그림의 개수를 한 줄로 출력합니다.

    추출한 표는 Markdown에 포함합니다. 그림은 Markdown 파일 옆의 images 폴더에
    PNG로 저장하고, 이미지 데이터가 없는 그림은 <!-- image -->로 표시합니다.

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
    # PDF 변환 단계에서 그림 영역의 이미지 데이터를 생성해야 PNG로 저장할 수 있습니다.
    converter = make_pdf_converter(generate_picture_images=True)
    document = parse(converter, input_path)

    pages = []
    for page_no in sorted(document.pages):
        page = document.export_to_markdown(
            # 이 번호에 해당하는 PDF 페이지만 Markdown으로 내보냅니다.
            page_no=page_no,
            # REFERENCED는 이미지 파일을 링크하고, EMBEDDED는 Base64로 포함합니다.
            # PLACEHOLDER는 그림 위치에 자리표시자만 넣습니다.
            image_mode=ImageRefMode.REFERENCED,
            # PLACEHOLDER 모드 또는 REFERENCED 모드에서 링크할 그림이 없을 때 쓰는 문자열입니다.
            image_placeholder="<!-- image -->",
            # 추출한 PNG를 Markdown 파일 옆의 images 폴더에 저장합니다.
            image_dir=output_path.parent / "images",
            # Markdown 이미지 링크에서 파일명 앞에 붙여 상대 경로를 만듭니다.
            image_uri_prefix="./images/",
        )
        pages.append(f"<!-- page: {page_no} -->\n\n{page}")

    write_text(output_path, "\n\n".join(pages))
    print(
        f"텍스트 {len(document.texts)}개, 표 {len(document.tables)}개, "
        f"그림 {len(document.pictures)}개"
    )


if __name__ == "__main__":
    # 변환기를 만들기 전에 .env에서 Docling 실행 환경 설정을 읽습니다.
    load_dotenv()
    output_path = LAB / "outputs" / "FILE_COMPLEX_PDF.md"
    save_pdf_markdown_with_images(FILE_COMPLEX_PDF, output_path)
