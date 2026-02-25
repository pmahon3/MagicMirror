/**
 * Magic Mirror - Google Apps Script Web App
 * Mobile control interface for managing chores
 *
 * Deploy this script as a web app with:
 * - Execute as: Me
 * - Who has access: Anyone with the link
 *
 * This script provides a mobile-friendly interface for:
 * - Viewing today's chores
 * - Marking chores complete
 * - Dismissing chores (requesting different ones)
 */

// CONFIGURATION - Update these values
const SHEET_ID = 'YOUR_SHEET_ID_HERE';  // Your Google Sheets ID
const CHORES_TAB = 'Chores';
const TODAY_TAB = 'Today';
const REROLL_LIMIT = 3;  // Maximum dismissals per slot per day

/**
 * Serve the HTML interface
 */
function doGet(e) {
  const template = HtmlService.createTemplateFromFile('Index');
  return template.evaluate()
    .setTitle('Magic Mirror Chores')
    .setXFrameOptionsMode(HtmlService.XFrameOptionsMode.ALLOWALL);
}

/**
 * Get today's chores with details
 */
function getTodayChores() {
  const ss = SpreadsheetApp.openById(SHEET_ID);
  const choresSheet = ss.getSheetByName(CHORES_TAB);
  const todaySheet = ss.getSheetByName(TODAY_TAB);

  const today = Utilities.formatDate(new Date(), Session.getScriptTimeZone(), 'yyyy-MM-dd');

  // Get all chores
  const choresData = choresSheet.getDataRange().getValues();
  const choresHeader = choresData[0];
  const chores = parseSheet(choresData);

  // Get today's chores
  const todayData = todaySheet.getDataRange().getValues();
  const todayChores = parseSheet(todayData).filter(tc => tc.date === today);

  // Combine data
  const result = todayChores.map(tc => {
    const chore = chores.find(c => c.id === tc.chore_id);
    if (!chore) return null;

    return {
      id: chore.id,
      name: chore.name,
      slot: tc.slot,
      status: tc.status,
      dismissCount: tc.dismiss_count || 0,
      canDismiss: (tc.dismiss_count || 0) < REROLL_LIMIT
    };
  }).filter(c => c !== null);

  return result;
}

/**
 * Mark a chore as complete
 */
function completeChore(choreId) {
  const ss = SpreadsheetApp.openById(SHEET_ID);
  const choresSheet = ss.getSheetByName(CHORES_TAB);
  const todaySheet = ss.getSheetByName(TODAY_TAB);

  const today = Utilities.formatDate(new Date(), Session.getScriptTimeZone(), 'yyyy-MM-dd');
  const now = new Date().toISOString();

  try {
    // Update Today tab - mark as done
    const todayData = todaySheet.getDataRange().getValues();
    const todayHeader = todayData[0];

    const dateCol = todayHeader.indexOf('date');
    const choreIdCol = todayHeader.indexOf('chore_id');
    const statusCol = todayHeader.indexOf('status');
    const tsCol = todayHeader.indexOf('last_action_ts');

    for (let i = 1; i < todayData.length; i++) {
      if (todayData[i][dateCol] === today && todayData[i][choreIdCol] === choreId) {
        todaySheet.getRange(i + 1, statusCol + 1).setValue('done');
        todaySheet.getRange(i + 1, tsCol + 1).setValue(now);
        break;
      }
    }

    // Update Chores tab - update last_done and clear snooze
    const choresData = choresSheet.getDataRange().getValues();
    const choresHeader = choresData[0];

    const idCol = choresHeader.indexOf('id');
    const lastDoneCol = choresHeader.indexOf('last_done');
    const snoozeCol = choresHeader.indexOf('snooze_until');

    for (let i = 1; i < choresData.length; i++) {
      if (choresData[i][idCol] === choreId) {
        choresSheet.getRange(i + 1, lastDoneCol + 1).setValue(today);
        choresSheet.getRange(i + 1, snoozeCol + 1).setValue('');
        break;
      }
    }

    return { success: true, message: 'Chore marked complete!' };

  } catch (error) {
    return { success: false, message: 'Error: ' + error.toString() };
  }
}

/**
 * Dismiss a chore and select a new one
 */
function dismissChore(choreId, slot) {
  const ss = SpreadsheetApp.openById(SHEET_ID);
  const choresSheet = ss.getSheetByName(CHORES_TAB);
  const todaySheet = ss.getSheetByName(TODAY_TAB);

  const today = Utilities.formatDate(new Date(), Session.getScriptTimeZone(), 'yyyy-MM-dd');
  const now = new Date().toISOString();

  try {
    // Get current dismiss count
    const todayData = todaySheet.getDataRange().getValues();
    const todayHeader = todayData[0];

    let dismissCount = 0;
    let rowIndex = -1;

    const dateCol = todayHeader.indexOf('date');
    const choreIdCol = todayHeader.indexOf('chore_id');
    const slotCol = todayHeader.indexOf('slot');
    const statusCol = todayHeader.indexOf('status');
    const dismissCol = todayHeader.indexOf('dismiss_count');
    const tsCol = todayHeader.indexOf('last_action_ts');

    for (let i = 1; i < todayData.length; i++) {
      if (todayData[i][dateCol] === today &&
          todayData[i][choreIdCol] === choreId &&
          todayData[i][slotCol] === slot) {
        dismissCount = todayData[i][dismissCol] || 0;
        rowIndex = i;
        break;
      }
    }

    if (dismissCount >= REROLL_LIMIT) {
      return { success: false, message: 'Maximum dismissals reached for today' };
    }

    // Mark current chore as dismissed
    if (rowIndex >= 0) {
      todaySheet.getRange(rowIndex + 1, statusCol + 1).setValue('dismissed');
      todaySheet.getRange(rowIndex + 1, dismissCol + 1).setValue(dismissCount + 1);
      todaySheet.getRange(rowIndex + 1, tsCol + 1).setValue(now);
    }

    // Calculate snooze duration
    const snoozeDays = Math.min(dismissCount + 1, 3);
    const snoozeUntil = new Date();
    snoozeUntil.setDate(snoozeUntil.getDate() + snoozeDays);
    const snoozeDate = Utilities.formatDate(snoozeUntil, Session.getScriptTimeZone(), 'yyyy-MM-dd');

    // Update snooze in Chores tab
    const choresData = choresSheet.getDataRange().getValues();
    const choresHeader = choresData[0];
    const idCol = choresHeader.indexOf('id');
    const snoozeCol = choresHeader.indexOf('snooze_until');

    for (let i = 1; i < choresData.length; i++) {
      if (choresData[i][idCol] === choreId) {
        choresSheet.getRange(i + 1, snoozeCol + 1).setValue(snoozeDate);
        break;
      }
    }

    // Select a new chore
    const newChore = selectReplacementChore(slot);

    if (!newChore) {
      return {
        success: false,
        message: 'No eligible chores available for replacement'
      };
    }

    // Add new chore to Today tab
    const newRow = [today, slot, newChore.id, 'active', dismissCount + 1, now];
    todaySheet.appendRow(newRow);

    return {
      success: true,
      message: `Replaced with: ${newChore.name}`,
      newChore: {
        id: newChore.id,
        name: newChore.name,
        slot: slot,
        status: 'active',
        dismissCount: dismissCount + 1
      }
    };

  } catch (error) {
    return { success: false, message: 'Error: ' + error.toString() };
  }
}

/**
 * Select a replacement chore
 */
function selectReplacementChore(slot) {
  const ss = SpreadsheetApp.openById(SHEET_ID);
  const choresSheet = ss.getSheetByName(CHORES_TAB);
  const todaySheet = ss.getSheetByName(TODAY_TAB);

  const today = Utilities.formatDate(new Date(), Session.getScriptTimeZone(), 'yyyy-MM-dd');
  const todayDate = new Date(today);

  // Get all chores
  const choresData = choresSheet.getDataRange().getValues();
  const chores = parseSheet(choresData);

  // Get chores already shown today
  const todayData = todaySheet.getDataRange().getValues();
  const todayChores = parseSheet(todayData);
  const shownToday = todayChores
    .filter(tc => tc.date === today)
    .map(tc => tc.chore_id);

  // Filter eligible chores
  const eligible = chores.filter(chore => {
    // Must be enabled
    if (!chore.enabled) return false;

    // Not already shown today
    if (shownToday.includes(chore.id)) return false;

    // Check snooze
    if (chore.snooze_until) {
      const snoozeDate = new Date(chore.snooze_until);
      if (todayDate <= snoozeDate) return false;
    }

    // Check min gap
    if (chore.last_done && chore.min_gap_days > 0) {
      const lastDone = new Date(chore.last_done);
      const daysSince = Math.floor((todayDate - lastDone) / (1000 * 60 * 60 * 24));
      if (daysSince < chore.min_gap_days) return false;
    }

    return true;
  });

  if (eligible.length === 0) return null;

  // Calculate weights and select
  const weighted = eligible.map(chore => {
    const urgency = calculateUrgency(chore, todayDate);
    const weight = Math.pow(urgency, 2.0);
    return { chore, weight };
  });

  // Weighted random selection
  const totalWeight = weighted.reduce((sum, w) => sum + w.weight, 0);
  let random = Math.random() * totalWeight;

  for (let item of weighted) {
    random -= item.weight;
    if (random <= 0) {
      return item.chore;
    }
  }

  return weighted[0].chore;
}

/**
 * Calculate urgency for a chore
 */
function calculateUrgency(chore, today) {
  const interval = chore.interval_days || 7;

  let daysSince;
  if (!chore.last_done) {
    daysSince = interval;
  } else {
    const lastDone = new Date(chore.last_done);
    daysSince = Math.floor((today - lastDone) / (1000 * 60 * 60 * 24));
  }

  const urgencyRatio = daysSince / interval;
  return Math.max(0, Math.min(2, urgencyRatio));
}

/**
 * Parse sheet data into objects
 */
function parseSheet(data) {
  if (data.length < 2) return [];

  const header = data[0];
  const rows = data.slice(1);

  return rows.map(row => {
    const obj = {};
    header.forEach((col, idx) => {
      const key = col.toString().toLowerCase().replace(/\s+/g, '_');
      let value = row[idx];

      // Parse booleans
      if (key === 'enabled') {
        value = ['TRUE', 'YES', '1', true].includes(value);
      }

      // Parse numbers
      if (['interval_days', 'min_gap_days', 'slot', 'dismiss_count'].includes(key)) {
        value = parseInt(value) || 0;
      }

      obj[key] = value;
    });
    return obj;
  });
}
