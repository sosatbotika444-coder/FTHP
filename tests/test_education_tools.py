from __future__ import annotations

from app.services.education_tools_service import EducationToolsService, GeoPoint


def test_education_tools_catalog_covers_all_subjects() -> None:
    subjects = {spec.subject for spec in EducationToolsService().catalog()}

    assert {
        "Математика",
        "Алгебра",
        "Геометрия",
        "Физика",
        "Химия",
        "Биология",
        "История",
        "География",
        "Литература",
        "Информатика",
        "Английский",
        "Русский",
        "Экономика",
        "Астрономия",
    }.issubset(subjects)


def test_leaflet_html_contains_openstreetmap_marker() -> None:
    html = EducationToolsService().leaflet_html(
        GeoPoint("Test Place", latitude=10.0, longitude=20.0, details="{}")
    )

    assert "leaflet" in html.lower()
    assert "openstreetmap" in html.lower()
    assert "10.0" in html
