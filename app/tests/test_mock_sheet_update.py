from app.tools.mock_sheets_tool import MockSheetsInterviewTool


def test_mock_sheet_creates_row_when_company_is_new():
    MockSheetsInterviewTool.rows = []
    tool = MockSheetsInterviewTool()

    result = tool.run({"company": "Acme", "status": "in_progress"})

    assert result["action"] == "created"
    assert MockSheetsInterviewTool.rows[0]["Company"] == "Acme"
    assert MockSheetsInterviewTool.rows[0]["APP.\nID"] == 1


def test_mock_sheet_updates_row_when_company_exists():
    MockSheetsInterviewTool.rows = [{"Company": "ACME", "Status": "applied"}]
    tool = MockSheetsInterviewTool()

    result = tool.run({"company": "Acme", "status": "in_progress", "current_round": "Round 3"})

    assert result["action"] == "updated"
    assert len(MockSheetsInterviewTool.rows) == 1
    assert MockSheetsInterviewTool.rows[0]["Status"] == "in_progress"
    assert MockSheetsInterviewTool.rows[0]["Round Completed"] == "Round 3"
