// Deutsche Texte für PrimeVue-Komponenten (DatePicker, MultiSelect, Paginator …).
// Schlüssel laut https://primevue.org/configuration/#locale
import type { PrimeVueLocaleOptions } from 'primevue/config'

export const localeDe: PrimeVueLocaleOptions = {
  accept: 'Ja',
  reject: 'Nein',
  choose: 'Auswählen',
  upload: 'Hochladen',
  cancel: 'Abbrechen',
  clear: 'Leeren',
  apply: 'Übernehmen',
  today: 'Heute',
  weekHeader: 'KW',
  firstDayOfWeek: 1,
  dateFormat: 'dd.mm.yy',
  dayNames: ['Sonntag', 'Montag', 'Dienstag', 'Mittwoch', 'Donnerstag', 'Freitag', 'Samstag'],
  dayNamesShort: ['So', 'Mo', 'Di', 'Mi', 'Do', 'Fr', 'Sa'],
  dayNamesMin: ['So', 'Mo', 'Di', 'Mi', 'Do', 'Fr', 'Sa'],
  // Österreichisch: Jänner
  monthNames: [
    'Jänner', 'Februar', 'März', 'April', 'Mai', 'Juni',
    'Juli', 'August', 'September', 'Oktober', 'November', 'Dezember',
  ],
  monthNamesShort: ['Jän', 'Feb', 'Mär', 'Apr', 'Mai', 'Jun', 'Jul', 'Aug', 'Sep', 'Okt', 'Nov', 'Dez'],
  chooseYear: 'Jahr wählen',
  chooseMonth: 'Monat wählen',
  chooseDate: 'Datum wählen',
  prevYear: 'Vorheriges Jahr',
  nextYear: 'Nächstes Jahr',
  prevMonth: 'Vorheriger Monat',
  nextMonth: 'Nächster Monat',
  prevDecade: 'Vorheriges Jahrzehnt',
  nextDecade: 'Nächstes Jahrzehnt',
  fileSizeTypes: ['B', 'KB', 'MB', 'GB', 'TB', 'PB', 'EB', 'ZB', 'YB'],
  emptyFilterMessage: 'Keine Treffer',
  emptyMessage: 'Keine Einträge',
  searchMessage: '{0} Ergebnisse',
  selectionMessage: '{0} ausgewählt',
  emptySelectionMessage: 'Nichts ausgewählt',
  emptySearchMessage: 'Keine Treffer',
  fileChosenMessage: '{0} Dateien',
  noFileChosenMessage: 'Keine Datei gewählt',
}
