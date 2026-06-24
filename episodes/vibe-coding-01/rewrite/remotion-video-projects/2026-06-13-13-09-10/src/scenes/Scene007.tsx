import type React from "react";
import { BaseVerticalScene, type Segment } from "./BaseVerticalScene";

const Scene007: React.FC<{ segments: Segment[] }> = ({ segments }) => {
  const beats = segments.map((segment) => segment.relativeStart + segment.relativeDuration);

  return (
    <BaseVerticalScene
      segments={segments}
      config={{
        eyebrow: `步骤五 / ${beats.length} beats`,
        number: "05",
        title: "再做代码设计",
        subtitle: "先搭结构，再让 AI 写实现",
        tone: "build",
        icon: "network",
        chips: ["前端", "后端", "数据", "接口"],
        cards: ["前端负责用户看到的部分", "后端负责规则和数据", "接口负责前后连接"],
        footer: "结构先行，生成更稳",
      }}
    />
  );
};

export default Scene007;
