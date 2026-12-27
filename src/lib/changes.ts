import venues from '../../content/venues.json';
import { activeChanges, checkChanges, jerusalemToday } from './schedule-changes.mjs';

const byName = (g: Record<string, unknown>) => Object.entries(g).map(([p, v]) => [p.split('/').pop()!, v] as [string, any]);
const files = import.meta.glob('../../content/schedule-changes/*.json', { eager: true, import: 'default' });
export const schedules = Object.fromEntries(
  byName(import.meta.glob('../../content/schedule/*.json', { eager: true, import: 'default' })).map(([f, s]) => [f.slice(0, -5), s]),
);
export { venues };

const DAYS = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];
// schema.org hours of a hall: the regular week, dated changes left out
export const openingHours = (venue: string) => {
  const slots = new Map<string, Set<number>>();
  for (const sd of Object.values(schedules))
    for (const s of sd.sessions) if (s.venue === venue) slots.set(`${s.start} ${s.end}`, (slots.get(`${s.start} ${s.end}`) ?? new Set()).add(s.day));
  return [...slots].sort().map(([slot, days]) => {
    const [opens, closes] = slot.split(' ');
    return { '@type': 'OpeningHoursSpecification', dayOfWeek: [...days].sort().map((d) => DAYS[d]), opens, closes };
  });
};

export const TODAY = jerusalemToday();
// a bad file fails the build; expired changes never reach the HTML (the daily CI rebuild drops them)
export const CHANGES = activeChanges(checkChanges(byName(files), schedules, venues), TODAY);
