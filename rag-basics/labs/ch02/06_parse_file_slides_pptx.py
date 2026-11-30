# 소스 경로: rag-basics/labs/ch02/06_parse_file_slides_pptx.py
"""PowerPoint 슬라이드를 Markdown으로 변환하고 그림을 추출합니다."""

from pathlib import Path

from docling_core.types.doc import ImageRefMode
from dotenv import load_dotenv
from lab_common import FILE_SLIDES_PPT, LAB, make_ppt_converter, parse, write_text


def save_slides_markdown(input_path: Path, output_path: Path) -> None:
    """슬라이드 번호가 표시된 Markdown을 저장하고 추출한 요소의 개수를 출력합니다.

    레거시 .ppt는 Docling이 LibreOffice를 사용해 .pptx로 변환한 뒤 읽습니다.
    추출한 그림은 Markdown 파일 옆의 images/ 폴더에 PNG로 저장합니다.
    추출할 수 없는 그림은 Markdown에 자리표시자로 남깁니다.
    """
    converter = make_ppt_converter()
    document = parse(converter, input_path)

    # Docling에서 슬라이드 한 장은 페이지 하나에 해당하며, 번호는 1부터 시작합니다.
    slides = []
    for slide_no in sorted(document.pages):
        slide = document.export_to_markdown(
            # 이 번호에 해당하는 슬라이드만 Markdown으로 내보냅니다.
            page_no=slide_no,
            # REFERENCED는 이미지 파일을 링크하고, EMBEDDED는 이미지를 Base64로 포함합니다.
            # PLACEHOLDER는 그림 위치에 자리표시자를 넣습니다.
            image_mode=ImageRefMode.REFERENCED,
            # PLACEHOLDER 모드에서 쓰며, REFERENCED 모드에서는 링크할 이미지가 없을 때 씁니다.
            image_placeholder="<!-- image -->",
            # 추출한 PNG를 Markdown 파일 옆의 images 폴더에 저장합니다.
            image_dir=output_path.parent / "images",
            # Markdown 이미지 링크의 파일명 앞에 붙여 상대 경로를 만듭니다.
            image_uri_prefix="./images/",
        )
        slides.append(f"<!-- page: {slide_no} -->\n\n{slide}")

    write_text(output_path, "\n\n".join(slides))
    print(
        f"텍스트 {len(document.texts)}개, 표 {len(document.tables)}개, "
        f"그림 {len(document.pictures)}개"
    )


if __name__ == "__main__":
    load_dotenv()
    output_path = LAB / "outputs" / "FILE_SLIDES_PPT.md"
    save_slides_markdown(FILE_SLIDES_PPT, output_path)
