import { computed } from 'vue'
import { useTheme } from './useTheme'

// Canvas needs resolved colors and does not repaint when CSS variables change.
export function useChartPalette() {
  const { theme } = useTheme()
  return computed(() => {
    const styles = getComputedStyle(document.documentElement)
    const color = (name: string) => styles.getPropertyValue('--' + name).trim()
    return {
      text: color('text'),
      muted: color('text-2'),
      grid: color('border'),
      surface: color('surface'),
      accent: color('accent'),
      highlight: color('accent-strong'),
      warning: color('warning'),
      fill: color('accent') + (theme.value === 'dark' ? '1f' : '17'),
      status: {
        passed: color('bar-passed'),
        failed: color('bar-failed'),
        broken: color('bar-broken'),
        other: color('bar-skipped'),
      },
      tooltip: {
        backgroundColor: color('surface-2'),
        titleColor: color('text'),
        bodyColor: color('text-2'),
        borderColor: color('border-strong'),
        borderWidth: 1,
        padding: 12,
        boxPadding: 5,
        usePointStyle: true,
      },
    }
  })
}

export function chartAxes(palette: ReturnType<typeof useChartPalette>['value']) {
  return {
    x: {
      border: { display: false },
      grid: { display: false },
      ticks: { color: palette.muted, maxRotation: 0, autoSkipPadding: 16 },
    },
    y: {
      border: { display: false },
      beginAtZero: true,
      grid: { color: palette.grid },
      ticks: { color: palette.muted, maxTicksLimit: 6 },
    },
  }
}
