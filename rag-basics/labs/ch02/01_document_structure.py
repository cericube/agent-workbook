# 소스 경로: rag-basics/labs/ch02/01_document_structure.py
"""2.1 DOCX, PDF, PPTX를 읽고 형식별 문서 구조를 비교합니다."""

from pathlib import Path
from typing import TypedDict

from docling_core.types.doc import (
    DocItem,
    DoclingDocument,
    GroupItem,
    TextItem,
)
from lab_common import (
    FILE_PRIVACY_DOCX,
    FILE_PRIVACY_PDF,
    FILE_SLIDES_PPT,
    OUTPUT,
    Location,
    locations,
    make_doc_converter,
    make_pdf_converter,
    make_ppt_converter,
    parse,
    write_json,
)


# reading_order.json에 저장할 요소 하나의 필드를 정의합니다.
class ReadingOrderItem(TypedDict):
    ref: str
    parent: str | None
    level: int
    label: str
    text_preview: str
    locations: list[Location]


# 문서 구조를 따라가며 읽기 순서와 계층을 확인할 수 있는 요약 목록을 만듭니다.
def collect_reading_order(document: DoclingDocument) -> list[ReadingOrderItem]:
    items: list[ReadingOrderItem] = []
    # 그룹을 포함해 목록 같은 묶음의 계층을 보존합니다. 본문 루트의 깊이는 0입니다.
    for item, level in document.iterate_items(with_groups=True):
        if not isinstance(item, (DocItem, GroupItem)):
            continue

        # 텍스트 요소에서만 미리보기를 만들고 아래에서 앞 100자로 자릅니다.
        text = item.text if isinstance(item, TextItem) else ""
        # 위치는 원본 페이지 번호와 영역 좌표입니다.
        # 그룹이나 위치 기록이 없는 요소에는 빈 목록을 저장합니다.
        item_locations = locations(item) if isinstance(item, DocItem) else []
        # ref와 parent로 document.json에서 현재 요소와 부모 요소를 찾을 수 있습니다.
        items.append(
            {
                "ref": item.self_ref,
                "parent": item.parent.cref if item.parent else None,
                "level": level,
                "label": item.label.value,
                "text_preview": text[:100],
                "locations": item_locations,
            }
        )
    return items


def save_document_structure(
    document: DoclingDocument, items: list[ReadingOrderItem], folder: Path
) -> None:
    """전체 구조, 읽기 순서, Markdown을 저장하고 JSON 복원 결과를 확인합니다."""
    folder.mkdir(parents=True, exist_ok=True)
    json_path = folder / "document.json"
    markdown = document.export_to_markdown()
    # 전체 구조 JSON에서 한글을 읽을 수 있도록 유니코드 이스케이프를 끕니다.
    document.save_as_json(json_path, ensure_ascii=False)
    write_json(folder / "reading_order.json", items)
    (folder / "document.md").write_text(markdown, encoding="utf-8")

    # 저장한 JSON으로 문서를 복원해 내보낸 Markdown이 원래 결과와 같은지 확인합니다.
    restored = DoclingDocument.load_from_json(json_path)
    if restored.export_to_markdown() != markdown:
        raise ValueError(f"JSON에서 복원한 문서의 Markdown이 다릅니다 ({json_path}).")


def print_document_summary(
    document: DoclingDocument, items: list[ReadingOrderItem]
) -> None:
    """요소별 개수와 읽기 순서상 처음 여섯 요소의 구조를 출력합니다."""
    print(
        f"그룹 {len(document.groups)}개, 텍스트 {len(document.texts)}개, "
        f"표 {len(document.tables)}개, 그림 {len(document.pictures)}개, "
        f"기록된 페이지 {len(document.pages)}개"
    )
    # 터미널에서는 깊이 한 단계마다 두 칸 들여써 계층을 보여 줍니다.
    for item in items[:6]:
        indent = "  " * item["level"]
        print(
            f"{indent}깊이 {item['level']} {item['ref']} {item['label']} "
            f"위치 {item['locations']} {item['text_preview']}"
        )


def main() -> None:
    """세 실습 문서를 변환하고 형식별로 구조를 출력하고 저장합니다."""
    # 입력 파일과 변환기 생성 함수를 짝지어 각 파일을 처리할 차례에 변환기를 만듭니다.
    inputs = (
        (FILE_PRIVACY_DOCX, make_doc_converter),
        (FILE_PRIVACY_PDF, make_pdf_converter),
        (FILE_SLIDES_PPT, make_ppt_converter),
    )
    for source, make_converter in inputs:
        print(f"\n{source.name}")
        # 변환이 성공한 문서의 구조만 수집해 출력하고 저장합니다.
        document = parse(make_converter(), source)
        items = collect_reading_order(document)
        # 형식별 폴더를 사용해 같은 이름의 결과 파일이 서로 덮어쓰이지 않게 합니다.
        folder = OUTPUT / "01_structure" / source.suffix.lstrip(".")
        print_document_summary(document, items)
        save_document_structure(document, items, folder)
        print(f"저장 경로 {folder}")


if __name__ == "__main__":
    main()
