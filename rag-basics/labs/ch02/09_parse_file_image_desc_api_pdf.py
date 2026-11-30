# 소스 경로: rag-basics/labs/ch02/09_parse_file_image_desc_api_pdf.py
"""ISMS-P 인증제도 PDF를 Gemini API의 그림 설명과 함께 Markdown으로 내보냅니다."""

from pathlib import Path

from docling_core.types.doc import ImageRefMode
from dotenv import load_dotenv
from lab_common import (
    FILE_COMPLEX_PDF,
    LAB,
    make_pdf_converter_with_gemini,
    parse,
    write_text,
)


def save_pdf_markdown_with_images(input_path: Path, output_path: Path) -> None:
    """PDF 본문과 표를 원본 쪽수가 표시된 Markdown 파일로 저장합니다.

    PDF에서 추출한 그림을 Gemini API에 보내 한국어 설명을 생성합니다.
    생성된 설명은 같은 Markdown에 포함합니다.
    그림은 출력 파일 옆 images 폴더에 PNG로 저장해 상대 경로로 연결합니다.
    내보낼 이미지 데이터가 없으면 그림 자리에 `<!-- image -->`를 넣습니다.

    변환을 시작하기 전에 기존 Markdown 파일을 삭제합니다.
    저장 후 변환 결과의 텍스트 요소, 표, 그림 개수를 출력합니다.
    """
    output_path.unlink(missing_ok=True)
    # 변환 결과에 PNG로 내보낼 이미지와 Markdown에 넣을 설명 메타데이터를 담도록 설정합니다.
    converter = make_pdf_converter_with_gemini(
        generate_picture_images=True, do_picture_description=True
    )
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
            # 내보낼 메타데이터는 그림 설명(description)으로 제한합니다.
            allowed_meta_names={"description"},
            # 그림 설명 앞에 [Description]을 붙입니다.
            mark_meta=True,
        )
        pages.append(f"<!-- page: {page_no} -->\n\n{page}")

    write_text(output_path, "\n\n".join(pages))
    print(
        f"텍스트 {len(document.texts)}개, 표 {len(document.tables)}개, "
        f"그림 {len(document.pictures)}개"
    )


if __name__ == "__main__":
    # 변환기를 만들기 전에 .env에서 Gemini API 키와 모델 이름, Docling 실행 설정을 읽습니다.
    load_dotenv()
    output_path = LAB / "outputs" / "FILE_COMPLEX_IMG_DESC_API_PDF.md"
    save_pdf_markdown_with_images(FILE_COMPLEX_PDF, output_path)
