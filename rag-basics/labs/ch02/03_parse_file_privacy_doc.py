# 소스 경로: rag-basics/labs/ch02/03_parse_file_privacy_doc.py
"""실습용 DOCX를 Markdown으로 변환하고 삽입 그림을 추출합니다."""

from pathlib import Path

from docling_core.types.doc import ImageRefMode
from dotenv import load_dotenv
from lab_common import FILE_PRIVACY_DOCX, LAB, make_doc_converter, parse, write_text


def save_docx_markdown(input_path: Path, output_path: Path) -> None:
    """DOCX의 본문과 표를 Markdown 파일 하나로 저장합니다.

    DOCX는 문단, 표, 이미지, 스타일, 여백, 용지 크기 등의 정보를 저장합니다.
    제 페이지는 Microsoft Word나 LibreOffice 같은 렌더링 엔진에서 계산합니다.
    동일한 DOCX 파일이라도 글꼴, 용지 크기, 여백, 렌더링 환경에 따라 페이지 구성이 달라질 수 있습니다.

    Docling으로 DOCX를 직접 읽으면 `document.pages`는 비어 있습니다.
    페이지별 Markdown이 필요하면 DOCX를 PDF로 변환한 뒤 PDF 페이지 번호를
    `export_to_markdown(page_no=...)`에 전달합니다.

    삽입 그림은 Markdown 파일 옆의 images 폴더에 PNG로 저장하고 상대 경로로
    링크합니다. 이미지 데이터가 없는 그림은 <!-- image -->로 표시합니다.
    저장한 뒤 텍스트 요소, 표, 그림의 개수를 출력합니다.
    """
    converter = make_doc_converter()
    document = parse(converter, input_path)

    # DOCX 변환 결과는 문서 구조를 담으므로 전체를 읽기 순서대로 내보냅니다.
    markdown = document.export_to_markdown(
        image_mode=ImageRefMode.REFERENCED,
        image_placeholder="<!-- image -->",
        image_dir=output_path.parent / "images",
        image_uri_prefix="./images/",
    )
    write_text(output_path, markdown)
    print(
        f"텍스트 {len(document.texts)}개, 표 {len(document.tables)}개, "
        f"그림 {len(document.pictures)}개"
    )


if __name__ == "__main__":
    # 변환기를 만들기 전에 .env에서 Docling 실행 설정을 읽습니다.
    load_dotenv()
    output_path = LAB / "outputs" / "FILE_PRIVACY_DOCX.md"
    save_docx_markdown(FILE_PRIVACY_DOCX, output_path)
