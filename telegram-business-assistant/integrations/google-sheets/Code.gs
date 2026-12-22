/**
 * Google Apps Script endpoint for the NovaSkill / Telegram email-capture task.
 * Bind this script to the workbook that contains the "Задача 1" and "Задача 2" sheets.
 * Configure Script Properties: SHEET_ID and WEBHOOK_SECRET.
 */
const TARGET_SHEET = "Задача 2";
const HEADERS = [
  "Дата и время (UTC)",
  "Email",
  "Telegram User ID",
  "Telegram username",
  "Telegram message key"
];

function setup() {
  const props = PropertiesService.getScriptProperties();
  if (!props.getProperty("SHEET_ID")) {
    throw new Error("Set SHEET_ID in Project Settings → Script Properties first.");
  }
  if (!props.getProperty("WEBHOOK_SECRET")) {
    throw new Error("Set WEBHOOK_SECRET in Project Settings → Script Properties first.");
  }
  const spreadsheet = SpreadsheetApp.openById(props.getProperty("SHEET_ID"));
  let sheet = spreadsheet.getSheetByName(TARGET_SHEET);
  if (!sheet) sheet = spreadsheet.insertSheet(TARGET_SHEET);
  if (sheet.getLastRow() === 0) {
    sheet.getRange(1, 1, 1, HEADERS.length).setValues([HEADERS]);
  }
  sheet.setFrozenRows(1);
  sheet.getRange(1, 1, 1, HEADERS.length)
    .setFontWeight("bold")
    .setBackground("#14243a")
    .setFontColor("#ffffff");
  sheet.setColumnWidth(1, 190);
  sheet.setColumnWidth(2, 260);
  sheet.setColumnWidth(3, 145);
  sheet.setColumnWidth(4, 180);
  sheet.setColumnWidth(5, 270);
  return "Google Sheet is ready: " + spreadsheet.getUrl();
}

function doPost(e) {
  const lock = LockService.getScriptLock();
  try {
    const props = PropertiesService.getScriptProperties();
    const expectedSecret = props.getProperty("WEBHOOK_SECRET");
    const sheetId = props.getProperty("SHEET_ID");
    if (!expectedSecret || !sheetId) return json({ ok: false, error: "server_not_configured" });

    const body = JSON.parse((e && e.postData && e.postData.contents) || "{}");
    if (!body.secret || body.secret !== expectedSecret) {
      return json({ ok: false, error: "unauthorized" });
    }
    const email = String(body.email || "").trim();
    if (email.length > 254 || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
      return json({ ok: false, error: "invalid_email" });
    }
    const messageKey = String(body.message_key || "").trim();
    if (!messageKey || messageKey.length > 200) {
      return json({ ok: false, error: "invalid_message_key" });
    }

    lock.waitLock(10000);
    const spreadsheet = SpreadsheetApp.openById(sheetId);
    const sheet = spreadsheet.getSheetByName(TARGET_SHEET);
    if (!sheet) throw new Error("Missing sheet: " + TARGET_SHEET + ". Run setup() first.");

    // Telegram may retry updates. Keep the message key unique in the destination sheet.
    const lastRow = sheet.getLastRow();
    if (lastRow >= 2) {
      const existing = sheet.getRange(2, 5, lastRow - 1, 1)
        .createTextFinder(messageKey)
        .matchEntireCell(true)
        .findNext();
      if (existing) return json({ ok: true, duplicate: true });
    }

    sheet.appendRow([
      String(body.created_at || new Date().toISOString()),
      email,
      String(body.telegram_user_id || ""),
      String(body.telegram_username || ""),
      messageKey
    ]);
    return json({ ok: true, duplicate: false });
  } catch (error) {
    console.error("append_failed", error && error.name ? error.name : "Error");
    return json({ ok: false, error: "append_failed" });
  } finally {
    if (lock.hasLock()) lock.releaseLock();
  }
}

function json(value) {
  return ContentService.createTextOutput(JSON.stringify(value))
    .setMimeType(ContentService.MimeType.JSON);
}
