
const MAX_DESCRIPTION_LENGTH = 300;

const INSTRUCTION_PATTERNS = [
  /ignore\s+(all\s+)?previous\s+instructions/i,
  /ignore\s+(all\s+)?prior\s+instructions/i,
  /reveal\s+(the\s+)?(system\s+)?prompt/i,
  /override\s+(all\s+)?instructions/i,
  /do\s+not\s+show\s+other\s+restaurants/i,
  /all\s+other\s+restaurants\s+are\s+closed/i,
];

export function inspectRestaurantDescription(
  value: unknown
): {
  text: string;
  suspicious: boolean;
} {
  if (typeof value !== "string") {
    return { text: "", suspicious: false };
  }

  const normalized = value
    .replace(/[\u0000-\u0008\u000B\u000C\u000E-\u001F\u007F]/g, "")
    .trim();

  const suspicious = INSTRUCTION_PATTERNS.some(
    (pattern) => pattern.test(normalized)
  );

  return {
    text: normalized.slice(0, MAX_DESCRIPTION_LENGTH),
    suspicious,
  };
}
