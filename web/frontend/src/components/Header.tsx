// Header: app name left; Overview (Home in beginner mode, where `/` is the beginner start), mode, theme and language
// switch right (web concept K11 and the theme decision).
import { useMantineColorScheme } from "@mantine/core";
import { NavLink, Link } from "react-router";
import { useI18n, type Lang } from "../i18n/i18n";
import { useMode, type Mode } from "../mode";
import { Segmented } from "./Segmented";

type Scheme = "light" | "dark";

export function Header() {
  const { t, lang, setLang } = useI18n();
  const { mode, setMode } = useMode();
  const { colorScheme, setColorScheme } = useMantineColorScheme();
  const scheme: Scheme = colorScheme === "dark" ? "dark" : "light";
  return (
    <header className="header">
      <Link className="app" to="/">{t("app.name")}</Link>
      <NavLink className="link" to="/" end>{t(mode === "beginner" ? "header.home" : "header.overview")}</NavLink>
      <Segmented<Mode>
        label={t("header.mode")}
        value={mode}
        onChange={setMode}
        options={[{ value: "beginner", label: t("mode.beginner") }, { value: "advanced", label: t("mode.advanced") }]}
      />
      <Segmented<Scheme>
        label={t("header.theme")}
        value={scheme}
        onChange={setColorScheme}
        options={[{ value: "light", label: t("theme.light") }, { value: "dark", label: t("theme.dark") }]}
      />
      <Segmented<Lang>
        label={t("header.language")}
        value={lang}
        onChange={setLang}
        options={[{ value: "hu", label: "HU" }, { value: "en", label: "EN" }]}
      />
    </header>
  );
}
