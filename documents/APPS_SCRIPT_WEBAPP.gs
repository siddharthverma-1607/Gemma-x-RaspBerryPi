const API_TOKEN = "REPLACE_WITH_APPS_SCRIPT_TOKEN";
const WORKSHEET_NAME = "Interview Tracker";
const HEADER_ROW = 4;
const DATA_START_ROW = 5;
const TABLE_START_COLUMN = 2;

const COL = {
  APP_ID: 1,
  ROLE: 2,
  COMPANY: 3,
  DESCRIPTION: 4,
  EXPERIENCE_REQUIRED: 5,
  HR_CONTACT: 6,
  STATUS: 7,
  ROUND_COMPLETED: 8,
  LAST_UPDATE_MADE: 9,
  DATE_OF_INTERVIEW: 10,
  EXPECTED_SHARED_FIX: 11,
  OFFERED_FIX: 12,
  ACTION_PENDING: 13,
  NOTES: 14,
};

function doPost(e) {
  try {
    const body = JSON.parse((e.postData && e.postData.contents) || "{}");

    if (body.token !== API_TOKEN) {
      return json({ ok: false, error: "Unauthorized" });
    }

    const sheet = getWorksheet();
    ensureHeaders(sheet);

    const company = clean(body.company);
    const role = clean(body.role);
    if (!company) {
      return json({ ok: false, error: "company is required" });
    }

    const existingRow = findExistingRow(sheet, company, role);
    const rowValues = buildRowValues(
      body,
      existingRow ? sheet.getRange(existingRow, TABLE_START_COLUMN, 1, 14).getValues()[0] : null
    );

    if (existingRow) {
      sheet.getRange(existingRow, TABLE_START_COLUMN, 1, rowValues.length).setValues([rowValues]);
      return json({ ok: true, action: "updated", row: existingRow, row_number: existingRow, company: company });
    }

    rowValues[COL.APP_ID - 1] = nextAppId(sheet);
    const newRow = Math.max(sheet.getLastRow() + 1, DATA_START_ROW);
    sheet.getRange(newRow, TABLE_START_COLUMN, 1, rowValues.length).setValues([rowValues]);
    return json({ ok: true, action: "created", row: newRow, row_number: newRow, app_id: rowValues[0], company: company });
  } catch (err) {
    return json({ ok: false, error: String(err), stack: err && err.stack ? err.stack : "" });
  }
}

function getWorksheet() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const sheet = ss.getSheetByName(WORKSHEET_NAME) || ss.getSheets()[0];
  if (!sheet) {
    throw new Error("Worksheet not found");
  }
  return sheet;
}

function ensureHeaders(sheet) {
  const headers = [
    "APP.\nID",
    "POSITION TITLE",
    "POSITION TITLE",
    "DESCRIPTION",
    "EXPERIENCE REQUIRED",
    "HR Contact",
    "Status",
    "Round Completed",
    "Last Update Made",
    "DATE OF INTERVIEW",
    "Expected Shared (Fix)",
    "Offered (Fix)",
    "Action Pending",
    "NOTES",
  ];

  const current = sheet.getRange(HEADER_ROW, TABLE_START_COLUMN, 1, headers.length).getValues()[0];
  const hasAnyHeader = current.some((value) => clean(value));
  if (!hasAnyHeader) {
    sheet.getRange(HEADER_ROW, TABLE_START_COLUMN, 1, headers.length).setValues([headers]);
  }
}

function buildRowValues(body, existing) {
  const row = existing ? existing.slice(0, 14) : new Array(14).fill("");

  setIfPresent(row, COL.ROLE, body.role);
  setIfPresent(row, COL.COMPANY, body.company);
  setIfPresent(row, COL.DESCRIPTION, body.description);
  setIfPresent(row, COL.EXPERIENCE_REQUIRED, body.experience_required);
  setIfPresent(row, COL.HR_CONTACT, body.hr_contact);
  setIfPresent(row, COL.STATUS, body.status);
  setIfPresent(row, COL.ROUND_COMPLETED, body.round_completed || body.current_round);
  row[COL.LAST_UPDATE_MADE - 1] = new Date();
  setIfPresent(row, COL.DATE_OF_INTERVIEW, body.date_of_interview || body.next_round_date || body.next_round);
  setIfPresent(row, COL.EXPECTED_SHARED_FIX, body.expected_shared);
  setIfPresent(row, COL.OFFERED_FIX, body.offered);
  setIfPresent(row, COL.ACTION_PENDING, body.action_pending);
  setIfPresent(row, COL.NOTES, body.notes || body.source_text);

  return row;
}

function findExistingRow(sheet, company, role) {
  const lastRow = sheet.getLastRow();
  if (lastRow < DATA_START_ROW) {
    return null;
  }

  const values = sheet.getRange(DATA_START_ROW, TABLE_START_COLUMN, lastRow - DATA_START_ROW + 1, 14).getValues();
  const targetCompany = normalize(company);
  const targetRole = normalize(role);

  for (let i = 0; i < values.length; i++) {
    const rowCompany = normalize(values[i][COL.COMPANY - 1]);
    const rowRole = normalize(values[i][COL.ROLE - 1]);
    const companyMatches = rowCompany && rowCompany === targetCompany;
    const roleMatches = !targetRole || !rowRole || rowRole === targetRole;
    if (companyMatches && roleMatches) {
      return DATA_START_ROW + i;
    }
  }
  return null;
}

function nextAppId(sheet) {
  const lastRow = sheet.getLastRow();
  if (lastRow < DATA_START_ROW) {
    return 1;
  }

  const ids = sheet
    .getRange(DATA_START_ROW, TABLE_START_COLUMN + COL.APP_ID - 1, lastRow - DATA_START_ROW + 1, 1)
    .getValues();
  let maxId = 0;
  ids.forEach((row) => {
    const value = Number(row[0]);
    if (!Number.isNaN(value) && value > maxId) {
      maxId = value;
    }
  });
  return maxId + 1;
}

function setIfPresent(row, column, value) {
  const cleaned = clean(value);
  if (cleaned !== "") {
    row[column - 1] = cleaned;
  }
}

function clean(value) {
  if (value === null || value === undefined) {
    return "";
  }
  return String(value).trim();
}

function normalize(value) {
  return clean(value).toLowerCase().replace(/\./g, "").replace(/\s+/g, " ");
}

function json(obj) {
  return ContentService
    .createTextOutput(JSON.stringify(obj))
    .setMimeType(ContentService.MimeType.JSON);
}
