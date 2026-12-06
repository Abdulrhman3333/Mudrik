// 3.2: text colour for the prototype. The App Spec has no text-colour token (schemas.Theme has mode,
// primary, background, radius, font, nav, density), so the renderer derives it.
// Decision (Rawan, 3.2): dark mode uses #F2F2F2 and light mode #1D2923, the neutral colours already
// used by the renderer. If the spec's background would make that colour hard to read (for example
// mode=dark with a light background), the other one is used instead: whichever has the higher
// WCAG contrast ratio against the background. See docs/renderer.md.
export const TEXT_ON_DARK = '#F2F2F2';
export const TEXT_ON_LIGHT = '#1D2923';

const channel = (c: number): number => {
  const v = c / 255;
  return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4;
};

/** WCAG relative luminance of a #RRGGBB colour. */
export function luminance(hex: string): number {
  const n = parseInt(hex.slice(1), 16);
  return 0.2126 * channel((n >> 16) & 255) + 0.7152 * channel((n >> 8) & 255) + 0.0722 * channel(n & 255);
}

/** WCAG contrast ratio between two #RRGGBB colours (1 to 21). */
export function contrast(a: string, b: string): number {
  const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x);
  return (hi + 0.05) / (lo + 0.05);
}

export function textColor(background: string, dark: boolean): string {
  const preferred = dark ? TEXT_ON_DARK : TEXT_ON_LIGHT;
  const other = dark ? TEXT_ON_LIGHT : TEXT_ON_DARK;
  return contrast(preferred, background) >= contrast(other, background) ? preferred : other;
}
