// Mantine theme built on the design tokens: Mantine components take their fonts, radius and colours from the same
// CSS variables as the own components (tokens.css), so both themes stay one design.
import { createTheme, type CSSVariablesResolver, type MantineColorsTuple } from "@mantine/core";

// Teal shades for Mantine's colour functions; index 7 is the light accent (#0e6f67), index 4 the dark one (#3cc7b4).
const teal: MantineColorsTuple = [
  "#e0f2ef", "#bfe6e0", "#94d8cd", "#66cbbb", "#3cc7b4", "#20a493", "#13877a", "#0e6f67", "#0b5a54", "#073f3b",
];

export const theme = createTheme({
  primaryColor: "teal",
  primaryShade: { light: 7, dark: 4 },
  colors: { teal },
  fontFamily: "var(--font-sans)",
  fontFamilyMonospace: "var(--font-mono)",
  headings: { fontFamily: "var(--font-sans)", fontWeight: "600" },
  defaultRadius: "md",
  radius: { xs: "2px", sm: "4px", md: "6px", lg: "8px", xl: "12px" },
  fontSizes: { xs: "12px", sm: "13px", md: "14px", lg: "16px", xl: "20px" },
});

// Mantine's own body, text and border colours follow the tokens in both themes.
export const cssVariablesResolver: CSSVariablesResolver = () => {
  const shared = {
    "--mantine-color-body": "var(--bg)",
    "--mantine-color-text": "var(--text)",
    "--mantine-color-dimmed": "var(--text-muted)",
    "--mantine-color-default-border": "var(--border-control)",
    "--mantine-color-default": "var(--surface)",
    "--mantine-color-default-hover": "var(--surface-hover)",
  };
  return { variables: {}, light: shared, dark: shared };
};
