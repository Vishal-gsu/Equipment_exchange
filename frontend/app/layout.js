import { Plus_Jakarta_Sans, Source_Serif_4 } from "next/font/google";
import "./globals.css";
import "./gate.css";
import "./landing.css";
import Shell from "../components/Shell";

const gateSans = Plus_Jakarta_Sans({
  subsets: ["latin"],
  weight: ["400", "500", "600", "700", "800"],
  variable: "--font-gate",
  display: "swap",
});

const editorialSerif = Source_Serif_4({
  subsets: ["latin"],
  weight: ["500", "600", "700"],
  variable: "--font-serif",
  display: "swap",
});

export const metadata = {
  title: "RePair — Repairing India's science by re-pairing its parts",
  description: "Discover reusable scientific equipment components across institutes and bring stopped instruments back into use.",
  referrer: "no-referrer",
};

const THEME_INIT = `
(function(){
  try {
    var saved = localStorage.getItem('equip_theme');
    var theme = saved === 'dark' || saved === 'light'
      ? saved
      : (window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light');
    document.documentElement.dataset.theme = theme;
  } catch (e) {}
})();
`;

export default function RootLayout({ children }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: THEME_INIT }} />
      </head>
      <body className={`${gateSans.variable} ${editorialSerif.variable}`}>
        <Shell>{children}</Shell>
      </body>
    </html>
  );
}
