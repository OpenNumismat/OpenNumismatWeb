import {computed} from "vue";
import { useLocalStorage } from "@vueuse/core";
import i18n from "@/i18n";
import {convertFraction, convertLinksToAnchors, dSys, nSys, formatYear} from "@/utils/formatter";
import {openedFile} from "@/composables/useSettings";

// Several columns shown as one: their non-empty values, comma-separated
const join = (get, columns) => columns.map(get).filter(Boolean).join(', ')

const plain = (column) => ({
  title: (settings) => settings.fields[column],
  row: (get, settings) => ({title: settings.fields[column], value: get(column)}),
})

// A text that can be long, shown below the other fields, with its links made clickable
const text = (column) => ({
  title: (settings) => settings.fields[column],
  row: (get, settings) => ({title: settings.fields[column], value: get(column), html: get(column) && convertLinksToAnchors(get(column))}),
})

// The fields the details can show. A field can stand for several columns.
// title: its name in the settings; row: its title and value (or html) for one coin, get reads a column
export const coinFields = {
  region: plain('region'),
  country: plain('country'),
  period: plain('period'),
  ruler: plain('ruler'),
  denomination: {
    title: () => i18n.global.t('Denomination'),
    row: (get, settings) => ({
      title: i18n.global.t('Denomination'),
      // Without a value there is no denomination: convertFraction would show an empty one as 0
      value: get('value') ? `${convertFraction(settings.convert_fraction, get('value'))} ${get('unit') ?? ''}`.trim() : null,
    }),
  },
  type: plain('type'),
  series: plain('series'),
  subjectshort: plain('subjectshort'),
  date: {
    title: (settings) => `${settings.fields['issuedate']} / ${settings.fields['year']}`,
    row: (get, settings) => get('issuedate')
      ? {title: settings.fields['issuedate'], value: dSys(get('issuedate'))}
      : {title: settings.fields['year'], value: get('year') && formatYear(settings.enable_bc, get('year'))},
  },
  mintage: {
    title: (settings) => settings.fields['mintage'],
    row: (get, settings) => ({title: settings.fields['mintage'], value: get('mintage') && nSys(get('mintage'))}),
  },
  material: plain('material'),
  diameter: plain('diameter'),
  mint: {
    title: (settings) => `${settings.fields['mint']} / ${settings.fields['mintmark']}`,
    row: (get, settings) => {
      if (get('mint') && get('mintmark'))
        return {title: settings.fields['mint'], value: `${get('mint')} (${get('mintmark')})`}
      if (get('mint'))
        return {title: settings.fields['mint'], value: get('mint')}
      return {title: settings.fields['mintmark'], value: get('mintmark')}
    },
  },
  designer: {
    title: (settings) => settings.fields['obversedesigner'],
    row: (get, settings) => ({title: settings.fields['obversedesigner'], value: join(get, ['obversedesigner', 'reversedesigner'])}),
  },
  classification: {
    title: () => i18n.global.t('Classification'),
    row: (get) => ({title: i18n.global.t('Classification'), value: join(get, ['catalognum1', 'catalognum2', 'catalognum3', 'catalognum4'])}),
  },
  grade: plain('grade'),
  storage: plain('storage'),
  condition: plain('condition'),
  quantity: plain('quantity'),
  paydate: {
    title: (settings) => settings.fields['paydate'],
    row: (get, settings) => ({title: settings.fields['paydate'], value: get('paydate') && dSys(get('paydate'))}),
  },
  payprice: {
    title: (settings) => settings.fields['payprice'],
    row: (get, settings) => ({title: settings.fields['payprice'], value: get('payprice') && nSys(get('payprice'))}),
  },
  payinfo: text('payinfo'),
  features: text('features'),
  note: text('note'),
}

// Shown when a file has no fields of its own: every field, in the order above.
// basic: also shown in the collapsed details of the stream layout
const basicFields = ['denomination', 'date', 'mintage', 'material', 'designer']
const defaultFields = Object.keys(coinFields).map(field => ({field, basic: basicFields.includes(field)}))

// The fields chosen in the settings, by file name
export const savedFields = useLocalStorage('fields', {})

// The basic fields come first, the others after them, each in their own order
export const sortByBasic = (fields) => [...fields.filter(item => item.basic), ...fields.filter(item => !item.basic)]

export const currentFields = computed(() => sortByBasic(savedFields.value[openedFile.value] ?? defaultFields))
