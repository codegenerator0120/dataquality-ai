export function buildNlRuleExamples(columnNames: string[]): string[] {
  if (columnNames.length === 0) return [];

  const find = (pattern: RegExp) => columnNames.find((name) => pattern.test(name));
  const examples: string[] = [];
  const seen = new Set<string>();

  const add = (phrase: string) => {
    if (!seen.has(phrase)) {
      seen.add(phrase);
      examples.push(phrase);
    }
  };

  const idCol = find(/^(id)$/i);
  const fkCol = find(/_(id)$/i) ?? find(/id$/i);
  const nameCol = find(/name/i);
  const emailCol = find(/email/i);
  const statusCol = find(/status/i);
  const typeCol = find(/type/i);
  const dateCol = find(/(date|_at)$/i);
  const amountCol = find(/(amount|value|salary|price)/i);
  const urlCol = find(/url/i);

  if (emailCol) add(`${emailCol} must be unique`);
  if (nameCol && nameCol !== emailCol) add(`${nameCol} must not be null`);
  if (idCol) add(`${idCol} must not be null`);
  else if (fkCol) add(`${fkCol} must not be null`);
  if (dateCol) add(`${dateCol} must not be null`);
  if (statusCol) add(`${statusCol} must be one of: active, inactive, pending`);
  else if (typeCol) add(`${typeCol} must not be null`);
  if (amountCol) add(`${amountCol} must be greater than 0`);
  if (urlCol) add(`${urlCol} must not be null`);

  for (const col of columnNames) {
    if (examples.length >= 5) break;
    add(`${col} must not be null`);
  }

  return examples.slice(0, 5);
}

export function buildNlPlaceholder(columnNames: string[]): string {
  const examples = buildNlRuleExamples(columnNames);
  if (examples.length === 0) return "Type a rule for a column in this table";
  return `e.g. ${examples[0]}`;
}
