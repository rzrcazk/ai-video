import type React from "react";
import { BaseVerticalScene, type Segment } from "./BaseVerticalScene";

const Scene003: React.FC<{ segments: Segment[] }> = ({ segments }) => {
  const beats = segments.map((segment) => segment.relativeStart + segment.relativeDuration);

  return (
    <BaseVerticalScene
      segments={segments}
      config={{
        eyebrow: `步骤一 / ${beats.length} beats`,
        number: "01",
        title: "先聊清楚",
        subtitle: "把模糊想法变成具体问题",
        tone: "process",
        icon: "chat",
        chips: ["谁来用", "解决什么", "第一眼看到什么"],
        cards: ["目标用户是谁", "核心痛点是什么", "打开后先完成哪一步"],
        footer: "不要急着写代码",
      }}
    />
  );
};

export default Scene003;
