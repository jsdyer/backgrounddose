export const measures = ['Argon-41', 'Xenon-133', 'Xenon-135', 'Total air KERMA'];
export const monthNames = ['January','February','March','April','May','June','July','August','September','October','November','December'];
export function label(station) {
  return station.name + ' (' + station.system + ')';
}
export function display(value) {
  if (value === '-') return 'Below detection';
  if (value === 'x') return 'Uncollected';
  if (typeof value !== 'number') return 'No published value';
  return value.toLocaleString('en-CA');
}
export function compare(stations, a, b, year, measure) {
  return monthNames.map((month, i) => {
    const date = year + '-' + String(i + 1).padStart(2,'0');
    const left = stations[a].months[date]?.[measure];
    const right = stations[b].months[date]?.[measure];
    return {month, left, right, difference: typeof left === 'number' && typeof right === 'number' ? left - right : null};
  });
}
export function summary(rows, a, b, year) {
  const matched = rows.filter(row => row.difference !== null);
  if (!matched.length) return 'No month in ' + year + ' has numeric readings for both stations.';
  const row = matched.at(-1);
  return matched.length + ' paired months in ' + year + '. In ' + row.month + ', ' + a + ' recorded ' + display(row.left) + ' nGy and ' + b + ' recorded ' + display(row.right) + ' nGy. The difference was ' + display(Math.abs(row.difference)) + ' nGy.';
}
