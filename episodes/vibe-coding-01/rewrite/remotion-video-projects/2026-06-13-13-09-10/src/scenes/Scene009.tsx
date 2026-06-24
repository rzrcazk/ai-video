import type React from "react";
import { BaseVerticalScene, type Segment } from "./BaseVerticalScene";

const Scene009: React.FC<{ segments: Segment[] }> = ({ segments }) => {
  const beats = segments.map((segment) => segment.relativeStart + segment.relativeDuration);

  return (
    <BaseVerticalScene
      segments={segments}
      config={{
        eyebrow: `总结 / ${beats.length} beats`,
        title: "先说清，再让 AI 写",
        subtitle: "Vibe Coding 的核心不是代码，是表达",
        tone: "finale",
        icon: "check",
        chips: ["表达", "拆分", "验证"],
        cards: ["不会写代码也可以开始", "但需求必须足够清楚", "收藏这套 7 步流程"],
        footer: "适合普通人的 AI 编程入门",
      }}
    />
  );
};

export default Scene009;
