// The shared portal animation updates its own controls after each state change.
export function translateField(host) {
  const labels = {
    'Pause motion Ⅱ':'Animation anhalten Ⅱ',
    'Enable motion ▷':'Animation starten ▷',
    'Pause generative graphics':'Animation anhalten',
    'Enable generative graphics':'Animation starten',
    'Cancel microphone ×':'Anfrage abbrechen ×',
    'Disable microphone ●':'Mikrofon aus ●',
    'Enable microphone ○':'Mikrofon an ○',
    'Move to bend · click or tap for a pulse. Microphone is off.':'Bewegen zum Verformen · Klicken oder tippen für einen Impuls. Mikrofon aus.',
    'Motion paused · enable motion to use the microphone.':'Animation pausiert. Für das Mikrofon die Animation starten.',
    'Pointer mode ready. Microphone mode is unavailable in this browser.':'Mikrofon im Browser nicht verfügbar. Steuerung per Maus oder Touch.',
    'Microphone stopped because the field left the screen.':'Mikrofon aus, da das Lichtfeld nicht mehr sichtbar ist.',
    'Microphone stopped when you left this tab.':'Mikrofon beim Tabwechsel ausgeschaltet.',
    'Microphone off · nothing recorded or sent.':'Mikrofon aus. Keine Aufnahme oder Übertragung.',
    'Microphone mode needs HTTPS and a supported browser. Pointer mode still works.':'Das Mikrofon benötigt HTTPS und einen kompatiblen Browser. Maus und Touch bleiben verfügbar.',
    'Allow microphone access, or cancel. No recording or playback.':'Mikrofonzugriff erlauben oder abbrechen. Keine Aufnahme oder Wiedergabe.',
    'Request timed out. You can try again; dismiss any open browser prompt.':'Zeit abgelaufen. Offene Browseranfrage schließen und erneut versuchen.',
    'Audio could not start. Press Enable microphone to retry.':'Audiostart fehlgeschlagen. Mikrofon erneut einschalten.',
    'Microphone disconnected. Pointer mode is still active.':'Mikrofon getrennt. Maus und Touch bleiben verfügbar.',
    'Microphone live · local analysis only. Sing, clap or play.':'Mikrofon aktiv · nur lokale Analyse. Singen, klatschen oder spielen.',
    'Microphone permission declined. Pointer mode still works.':'Mikrofonzugriff abgelehnt. Maus und Touch bleiben verfügbar.',
    'No microphone found. Pointer mode still works.':'Kein Mikrofon gefunden. Maus und Touch bleiben verfügbar.',
    'Microphone unavailable. Check your device or browser permissions.':'Mikrofon nicht verfügbar. Geräteeinstellungen und Browserberechtigungen prüfen.'
  };
  const observer = new MutationObserver(records => {
    for (const {target} of records) {
      const text = labels[target.textContent];
      if (text) target.textContent = text;
      const aria = labels[target.getAttribute('aria-label')];
      if (aria) target.setAttribute('aria-label', aria);
    }
  });
  for (const el of host.querySelectorAll('button, #field-status'))
    observer.observe(el,{childList:true,attributeFilter:['aria-label']});
}
