importScripts('garden.js');
// Local-only witness journal. No network, no upload, ever.
chrome.tabs.onUpdated.addListener(async (id, info, tab) => {
  if (info.status !== 'complete' || !tab.url) return;
  const {journal=[]} = await chrome.storage.local.get('journal');
  const entry = FocusGarden.witnessEntry(tab, {url: tab.url}, Date.now());
  if (entry.grade !== 'clean') {
    journal.push(entry);
    await chrome.storage.local.set({journal: journal.slice(-500)});
  }
});
chrome.alarms.create('water', {periodInMinutes: 30});
chrome.alarms.onAlarm.addListener(async () => {
  const tabs = await chrome.tabs.query({});
  const score = FocusGarden.gardenScore(tabs.map(t=>({lastAccessed:t.lastAccessed,pinned:t.pinned,weeds:0})), Date.now());
  chrome.action.setBadgeText({text: String(score.score)});
});
