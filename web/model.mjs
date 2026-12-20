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
export function summary(rows, a, b, year, selected) {
  const matched = rows.filter(row => row.difference !== null);
  if (!matched.length) return 'No month in ' + year + ' has numeric readings for both stations.';
  const row = selected || matched.at(-1);
  const period = matched.length + (matched.length === 1 ? ' paired month in ' : ' paired months in ') + year;
  if (row.difference === null) return period + '. ' + row.month + ' does not have a numeric reading for both stations.';
  return period + '. In ' + row.month + ', ' + a + ' recorded ' + display(row.left) + ' nGy and ' + b + ' recorded ' + display(row.right) + ' nGy. The difference was ' + display(Math.abs(row.difference)) + ' nGy.';
}

// Keep the most recent month on ties. Missing pairs have no numeric gap.
export function highlights(rows) {
  let widest, latest;
  for (const row of rows) {
    if (row.difference === null) continue;
    latest = row;
    if (!widest || Math.abs(row.difference) >= Math.abs(widest.difference)) widest = row;
  }
  const fallback = latest || rows.findLast(r => [r.left, r.right].some(v => v != null)) || rows[0];
  return {widest, latest, fallback};
}
