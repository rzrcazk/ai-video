import type React from "react";
import { BaseVerticalScene, type Segment } from "./BaseVerticalScene";

const Scene001: React.FC<{ segments: Segment[] }> = ({ segments }) => {
  const beats = segments.map((segment) => segment.relativeStart + segment.relativeDuration);

  return (
    <BaseVerticalScene
      segments={segments}
      config={{
        eyebrow: `开场 / ${beats.length} beats`,
        title: "别把 AI 当许愿池",
        subtitle: "Vibe Coding 的第一坑：一句话开写",
        tone: "hook",
        icon: "alert",
        chips: ["不是许愿", "先说清", "再开工"],
        cards: ["真正的门槛不是代码", "而是把想法讲明白", "先定义问题，再交给 AI"],
        footer: "小红书竖屏版",
      }}
    />
  );
};

export default Scene001;
