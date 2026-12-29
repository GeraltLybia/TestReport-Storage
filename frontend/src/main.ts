import { createApp } from 'vue'
import PrimeVue from 'primevue/config'
import Aura from '@primeuix/themes/aura'
import './assets/style/global.css'
import './assets/style/ui.css'
import App from './App.vue'
import router from './router'

createApp(App)
  .use(router)
  .use(PrimeVue, {
    locale: {
      firstDayOfWeek: 1,
      today: 'Сегодня',
      clear: 'Очистить',
      dayNames: 'Воскресенье Понедельник Вторник Среда Четверг Пятница Суббота'.split(' '),
      dayNamesShort: 'Вс Пн Вт Ср Чт Пт Сб'.split(' '),
      dayNamesMin: 'Вс Пн Вт Ср Чт Пт Сб'.split(' '),
      monthNames: 'Январь Февраль Март Апрель Май Июнь Июль Август Сентябрь Октябрь Ноябрь Декабрь'.split(' '),
      monthNamesShort: 'Янв Фев Мар Апр Май Июн Июл Авг Сен Окт Ноя Дек'.split(' '),
      emptyMessage: 'Нет данных',
      emptyFilterMessage: 'Ничего не найдено',
      searchMessage: 'Найдено вариантов: {0}',
      emptySearchMessage: 'Ничего не найдено',
      selectionMessage: 'Выбрано: {0}',
      emptySelectionMessage: 'Ничего не выбрано',
      aria: { close: 'Закрыть', selectAll: 'Выбрать всё', unselectAll: 'Снять выделение' },
    },
    theme: { preset: Aura, options: { cssLayer: true, darkModeSelector: '[data-theme="dark"]' } },
  })
  .mount('#app')
