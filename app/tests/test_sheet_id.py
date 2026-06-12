from app.services.sheet_id import resolve_google_sheet_id


def test_resolve_google_sheet_id_from_url():
    fake_sheet_id = "1abcDEFghiJKLmnoPQRstuVWxyz1234567890abc"
    sheet_id = resolve_google_sheet_id(
        sheet_url=f"https://docs.google.com/spreadsheets/d/{fake_sheet_id}/edit?usp=sharing"
    )

    assert sheet_id == fake_sheet_id
