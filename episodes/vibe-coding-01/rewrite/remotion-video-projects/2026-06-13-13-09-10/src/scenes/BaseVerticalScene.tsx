import type React from "react";
import { interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import {
  AlertCircle,
  Bot,
  Braces,
  Bug,
  CheckCircle2,
  FileText,
  GitBranch,
  LayoutTemplate,
  MessageSquareText,
  MousePointerClick,
  Network,
  Sparkles,
} from "lucide-react";

type Segment = {
  text: string;
  relativeStart: number;
  relativeDuration: number;
};

type SceneTone = "hook" | "concept" | "process" | "design" | "build" | "finale";

type SceneConfig = {
  eyebrow: string;
  title: string;
  subtitle: string;
  number?: string;
  tone: SceneTone;
  chips: string[];
  cards: string[];
  footer: string;
  icon: "alert" | "bot" | "chat" | "doc" | "branch" | "layout" | "network" | "code" | "bug" | "check";
};

const palette: Record<SceneTone, { bg: string; panel: string; primary: string; secondary: string; text: string; muted: string }> = {
  hook: {
    bg: "#101820",
    panel: "#f8efe2",
    primary: "#ff5a3c",
    secondary: "#ffd166",
    text: "#fff8ec",
    muted: "#f7c6b2",
  },
  concept: {
    bg: "#13221f",
    panel: "#ecf8f3",
    primary: "#2dd4bf",
    secondary: "#f8c537",
    text: "#f3fff9",
    muted: "#b9dfd4",
  },
  process: {
    bg: "#171724",
    panel: "#f5f1ff",
    primary: "#8b5cf6",
    secondary: "#67e8f9",
    text: "#fbf9ff",
    muted: "#d7ccff",
  },
  design: {
    bg: "#1d1b16",
    panel: "#fff7df",
    primary: "#f59e0b",
    secondary: "#34d399",
    text: "#fff9e8",
    muted: "#ead9a7",
  },
  build: {
    bg: "#121826",
    panel: "#eaf2ff",
    primary: "#60a5fa",
    secondary: "#fb7185",
    text: "#f5f9ff",
    muted: "#bdd4f6",
  },
  finale: {
    bg: "#161616",
    panel: "#f9f3e7",
    primary: "#22c55e",
    secondary: "#f97316",
    text: "#fffaf0",
    muted: "#cfe8d7",
  },
};

const iconMap = {
  alert: AlertCircle,
  bot: Bot,
  chat: MessageSquareText,
  doc: FileText,
  branch: GitBranch,
  layout: LayoutTemplate,
  network: Network,
  code: Braces,
  bug: Bug,
  check: CheckCircle2,
};

const clampIndex = (value: number, max: number) => Math.max(0, Math.min(value, max));

const activeSegmentIndex = (segments: Segment[], frame: number, fps: number) => {
  const currentMs = (frame / fps) * 1000;
  let active = 0;

  for (let i = 0; i < segments.length; i += 1) {
    const segment = segments[i];
    if (currentMs >= segment.relativeStart) {
      active = i;
    }
  }

  return clampIndex(active, segments.length - 1);
};

const reveal = (frame: number, delay: number) =>
  spring({
    frame: frame - delay,
    fps: 30,
    config: {
      damping: 18,
      stiffness: 120,
      mass: 0.75,
    },
  });

const cardStyle = (progress: number, index: number, colors: (typeof palette)[SceneTone]): React.CSSProperties => ({
  opacity: interpolate(progress, [0, 0.35, 1], [0, 0.75, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }),
  transform: `translateY(${interpolate(progress, [0, 1], [46, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" })}px) scale(${interpolate(progress, [0, 1], [0.96, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" })})`,
  border: `2px solid ${index % 2 === 0 ? colors.primary : colors.secondary}`,
});

export const BaseVerticalScene: React.FC<{ segments: Segment[]; config: SceneConfig }> = ({ segments, config }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const colors = palette[config.tone];
  const Icon = iconMap[config.icon];
  const activeIndex = activeSegmentIndex(segments, frame, fps);
  const caption = segments[activeIndex]?.text ?? "";
  const titleIn = reveal(frame, 4);
  const iconPulse = 1 + Math.sin(frame / 10) * 0.035;

  return (
    <div
      style={{
        position: "absolute",
        inset: 0,
        overflow: "hidden",
        background:
          `radial-gradient(circle at 18% 14%, ${colors.primary}33 0, transparent 28%),` +
          `radial-gradient(circle at 88% 28%, ${colors.secondary}2f 0, transparent 24%), ${colors.bg}`,
        color: colors.text,
        fontFamily:
          'Inter, "PingFang SC", "Microsoft YaHei", system-ui, -apple-system, BlinkMacSystemFont, sans-serif',
      }}
    >
      <div
        style={{
          position: "absolute",
          inset: 42,
          border: `2px solid ${colors.text}1f`,
          borderRadius: 36,
        }}
      />

      <div
        style={{
          position: "absolute",
          top: 84,
          left: 72,
          right: 72,
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          gap: 24,
          opacity: titleIn,
          transform: `translateY(${interpolate(titleIn, [0, 1], [30, 0])}px)`,
        }}
      >
        <div>
          <div style={{ color: colors.muted, fontSize: 30, fontWeight: 700 }}>{config.eyebrow}</div>
          <div style={{ marginTop: 18, fontSize: 76, lineHeight: 1.05, fontWeight: 900, letterSpacing: 0 }}>
            {config.title}
          </div>
          <div style={{ marginTop: 18, color: colors.muted, fontSize: 32, lineHeight: 1.35, fontWeight: 650 }}>
            {config.subtitle}
          </div>
        </div>

        <div
          style={{
            width: 146,
            height: 146,
            borderRadius: 34,
            background: colors.panel,
            color: colors.bg,
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            transform: `scale(${iconPulse})`,
            boxShadow: `0 24px 70px ${colors.primary}3f`,
          }}
        >
          <Icon size={72} strokeWidth={2.4} />
        </div>
      </div>

      {config.number ? (
        <div
          style={{
            position: "absolute",
            top: 332,
            left: 72,
            width: 150,
            height: 150,
            borderRadius: 999,
            border: `4px solid ${colors.primary}`,
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            color: colors.primary,
            fontSize: 62,
            fontWeight: 950,
            opacity: interpolate(titleIn, [0, 1], [0, 1]),
          }}
        >
          {config.number}
        </div>
      ) : null}

      <div
        style={{
          position: "absolute",
          top: 500,
          left: 72,
          right: 72,
          display: "flex",
          flexWrap: "wrap",
          gap: 18,
        }}
      >
        {config.chips.map((chip, index) => {
          const progress = reveal(frame, 12 + index * 5);
          return (
            <div
              key={chip}
              style={{
                opacity: progress,
                transform: `translateY(${interpolate(progress, [0, 1], [24, 0])}px)`,
                padding: "16px 24px",
                borderRadius: 999,
                background: index % 2 === 0 ? `${colors.primary}26` : `${colors.secondary}28`,
                color: colors.text,
                border: `1.5px solid ${index % 2 === 0 ? colors.primary : colors.secondary}`,
                fontSize: 29,
                fontWeight: 800,
              }}
            >
              {chip}
            </div>
          );
        })}
      </div>

      <div
        style={{
          position: "absolute",
          top: 730,
          left: 72,
          right: 72,
          display: "grid",
          gridTemplateColumns: "1fr",
          gap: 28,
        }}
      >
        {config.cards.map((card, index) => {
          const progress = reveal(frame, 24 + index * 10);
          return (
            <div
              key={card}
              style={{
                ...cardStyle(progress, index, colors),
                minHeight: 138,
                borderRadius: 30,
                background: colors.panel,
                color: colors.bg,
                padding: "32px 36px",
                display: "flex",
                alignItems: "center",
                gap: 26,
                boxShadow: "0 18px 54px rgba(0,0,0,0.22)",
              }}
            >
              <div
                style={{
                  width: 54,
                  height: 54,
                  borderRadius: 18,
                  background: index % 2 === 0 ? colors.primary : colors.secondary,
                  color: colors.bg,
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "center",
                  flexShrink: 0,
                }}
              >
                <Sparkles size={28} strokeWidth={2.6} />
              </div>
              <div style={{ fontSize: 42, lineHeight: 1.22, fontWeight: 900 }}>{card}</div>
            </div>
          );
        })}
      </div>

      <div
        style={{
          position: "absolute",
          left: 72,
          right: 72,
          bottom: 250,
          borderRadius: 34,
          padding: "28px 34px",
          background: "rgba(0, 0, 0, 0.38)",
          border: `1.5px solid ${colors.text}22`,
        }}
      >
        <div style={{ color: colors.muted, fontSize: 24, fontWeight: 800, marginBottom: 12 }}>当前字幕</div>
        <div style={{ color: "#ffffff", fontSize: 44, lineHeight: 1.26, fontWeight: 900 }}>{caption}</div>
      </div>

      <div
        style={{
          position: "absolute",
          left: 72,
          right: 72,
          bottom: 94,
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          color: colors.muted,
          fontSize: 27,
          fontWeight: 800,
        }}
      >
        <span>{config.footer}</span>
        <MousePointerClick size={34} strokeWidth={2.4} color={colors.secondary} />
      </div>
    </div>
  );
};

export type { SceneConfig, Segment };
