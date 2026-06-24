import type React from "react";
import { BaseVerticalScene, type Segment } from "./BaseVerticalScene";

const Scene004: React.FC<{ segments: Segment[] }> = ({ segments }) => {
  const beats = segments.map((segment) => segment.relativeStart + segment.relativeDuration);

  return (
    <BaseVerticalScene
      segments={segments}
      config={{
        eyebrow: `步骤二 / ${beats.length} beats`,
        number: "02",
        title: "沉淀需求文档",
        subtitle: "把聊天变成 AI 能执行的说明书",
        tone: "process",
        icon: "doc",
        chips: ["页面", "按钮", "输入输出", "异常情况"],
        cards: ["不要写“高级一点”", "写清每个页面做什么", "把边界情况提前列出来"],
        footer: "文档越清楚，返工越少",
      }}
    />
  );
};

export default Scene004;
