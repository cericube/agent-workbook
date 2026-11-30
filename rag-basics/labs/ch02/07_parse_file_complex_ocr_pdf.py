# 소스 경로: rag-basics/labs/ch02/07_parse_file_complex_ocr_pdf.py
"""ISMS-P 인증제도 스캔 PDF를 OCR로 읽어 Markdown과 그림 파일을 저장합니다."""

from pathlib import Path

from docling_core.types.doc import ImageRefMode
from dotenv import load_dotenv
from lab_common import FILE_SCAN_PDF, LAB, make_pdf_converter, parse, write_text


def save_pdf_markdown_with_images(input_path: Path, output_path: Path) -> None:
    """스캔 PDF의 본문과 표를 페이지 번호가 표시된 Markdown 파일로 저장합니다.

    EasyOCR로 각 페이지 전체에서 한국어와 영어를 인식합니다.
    그림은 출력 파일 옆 images 폴더에 PNG로 저장해 상대 경로로 연결합니다.
    내보낼 이미지 데이터가 없으면 그림 자리에 `<!-- image -->`를 넣습니다.

    변환을 시작하기 전에 기존 Markdown 파일을 삭제합니다.
    저장 후 변환 결과의 텍스트 요소, 표, 그림 개수를 출력합니다.
    """
    output_path.unlink(missing_ok=True)
    # PNG로 내보낼 그림 데이터는 PDF 변환 단계에서 생성합니다.
    converter = make_pdf_converter(ocr=True, generate_picture_images=True)
    document = parse(converter, input_path)

    # PDF 페이지 순서대로 내보내고 각 페이지 시작에 원본 쪽수를 기록합니다.
    pages = []
    for page_no in sorted(document.pages):
        page = document.export_to_markdown(
            page_no=page_no,
            image_mode=ImageRefMode.REFERENCED,
            image_placeholder="<!-- image -->",
            image_dir=output_path.parent / "images",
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
    output_path = LAB / "outputs" / "FILE_SCAN_PDF.md"
    save_pdf_markdown_with_images(FILE_SCAN_PDF, output_path)
