export interface Entry {
  id: string;
  speaker: "You" | "Interviewer";
  text: string;
  final: boolean;
}

/** Adds or updates one speech segment. Order is the order segments first appeared. */
export function applySegment(list: Entry[], entry: Entry): Entry[] {
  if (!entry.text.trim()) return list;
  const index = list.findIndex((e) => e.id === entry.id);
  if (index < 0) return [...list, entry];
  if (list[index].final && !entry.final) return list; // a late interim never undoes final text
  return list.map((e, i) => (i === index ? entry : e));
}
