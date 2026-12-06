import './globals.css';
import type {ReactNode} from 'react';
import {Noto_Sans_Arabic} from 'next/font/google';

// 3.2: Arabic UI font. next/font downloads it at build time and serves it from our own origin,
// so the running app makes no request to Google. Exposed as --font-arabic for the CSS stacks.
const arabic = Noto_Sans_Arabic({subsets: ['arabic'], weight: ['400', '600', '700'], display: 'swap', variable: '--font-arabic'});

export default function Layout({children}: {children: ReactNode}) {
  return <html lang="ar" dir="rtl" className={arabic.variable}><body>{children}</body></html>;
}
