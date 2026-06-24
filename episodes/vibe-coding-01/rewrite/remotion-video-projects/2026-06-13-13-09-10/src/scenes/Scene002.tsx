import type React from "react";
import { BaseVerticalScene, type Segment } from "./BaseVerticalScene";

const Scene002: React.FC<{ segments: Segment[] }> = ({ segments }) => {
  const beats = segments.map((segment) => segment.relativeStart + segment.relativeDuration);

  return (
    <BaseVerticalScene
      segments={segments}
      config={{
        eyebrow: `概念 / ${beats.length} beats`,
        title: "AI 是工程搭子",
        subtitle: "它很快，但不会读心",
        tone: "concept",
        icon: "bot",
        chips: ["写代码", "改页面", "查问题"],
        cards: ["你负责说清目标", "AI 负责快速执行", "产品样子必须先描述出来"],
        footer: "先沟通，再生成",
      }}
    />
  );
};

export default Scene002;
