import { definePreset } from '@primeuix/themes'
import Aura from '@primeuix/themes/aura'

// The application palette in global.css already adapts to data-theme.
const surface = { background: 'var(--surface)', borderColor: 'var(--border)', color: 'var(--text)' }
const highlight = { background: 'var(--accent-soft)', color: 'var(--accent-strong)' }
const secondary = {
  color: 'var(--text-2)',
  borderColor: 'var(--border-strong)',
  hoverBackground: 'var(--surface-2)',
  activeBackground: 'var(--accent-soft)',
}
const colors = {
  primary: {
    color: 'var(--accent)',
    hoverColor: 'var(--btn-primary-hover)',
    activeColor: 'var(--accent-strong)',
    contrastColor: 'var(--btn-primary-text)',
  },
  text: { color: 'var(--text)', hoverColor: 'var(--text)', mutedColor: 'var(--text-3)' },
  content: { ...surface, hoverBackground: 'var(--surface-2)', hoverColor: 'var(--text)' },
  overlay: { select: surface, popover: surface, modal: surface },
  highlight: { ...highlight, focusBackground: highlight.background, focusColor: highlight.color },
  mask: { background: 'var(--scrim)' },
  formField: {
    ...surface,
    background: 'var(--surface-2)',
    hoverBorderColor: 'var(--border-strong)',
    focusBorderColor: 'var(--accent)',
    placeholderColor: 'var(--text-3)',
    invalidBorderColor: 'var(--danger)',
  },
  list: { option: { focusBackground: 'var(--surface-2)', focusColor: 'var(--text)' } },
}
const button = {
  outlined: {
    secondary,
    danger: { color: 'var(--danger)', borderColor: 'var(--danger-border)', hoverBackground: 'var(--danger-soft)' },
  },
  text: { primary: { color: highlight.color, hoverBackground: highlight.background }, secondary },
  link: { color: highlight.color, hoverColor: highlight.color, activeColor: highlight.color },
}
const toggle = {
  root: {
    ...secondary,
    background: 'var(--surface-2)',
    hoverColor: 'var(--text)',
    checkedColor: highlight.color,
    checkedBorderColor: 'var(--border-strong)',
    checkedBackground: highlight.background,
  },
  content: { checkedBackground: 'transparent' },
}
const tags = {
  success: { background: 'var(--success-soft)', color: 'var(--success)' },
  danger: { background: 'var(--danger-soft)', color: 'var(--danger)' },
  warn: { background: 'var(--warning-soft)', color: 'var(--warning)' },
  info: highlight,
  secondary: { background: 'var(--surface-2)', color: 'var(--text-2)' },
}
const messages = {
  error: { ...tags.danger, borderColor: 'var(--danger-border)' },
  warn: { ...tags.warn, borderColor: 'var(--warning-soft)' },
  info: { ...highlight, borderColor: 'var(--accent-soft)' },
}
const table = { root: { borderColor: 'var(--border)' } }

export default definePreset(Aura, {
  semantic: {
    formField: { borderRadius: '10px', paddingY: '0.6rem', sm: { fontSize: '0.82rem' } },
    focusRing: { color: 'var(--accent)' },
    colorScheme: { light: colors, dark: colors },
  },
  components: {
    button: { colorScheme: { light: button, dark: button } },
    message: { colorScheme: { light: messages, dark: messages } },
    togglebutton: {
      content: { checkedShadow: 'none', sm: { padding: '0.25rem 0.45rem' } },
      colorScheme: { light: toggle, dark: toggle },
    },
    tag: {
      root: { fontSize: '0.75rem', fontWeight: '600', padding: '0.15rem 0.55rem' },
      colorScheme: { light: tags, dark: tags },
    },
    datatable: {
      colorScheme: { light: table, dark: table },
      headerCell: { background: 'var(--surface-2)', color: 'var(--text-2)', padding: '0.75rem 0.6rem' },
      bodyCell: { padding: '0.75rem 0.6rem' },
      sortIcon: { color: highlight.color },
    },
  },
})
