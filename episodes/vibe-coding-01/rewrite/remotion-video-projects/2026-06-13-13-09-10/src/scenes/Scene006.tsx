import type React from "react";
import { BaseVerticalScene, type Segment } from "./BaseVerticalScene";

const Scene006: React.FC<{ segments: Segment[] }> = ({ segments }) => {
  const beats = segments.map((segment) => segment.relativeStart + segment.relativeDuration);

  return (
    <BaseVerticalScene
      segments={segments}
      config={{
        eyebrow: `步骤四 / ${beats.length} beats`,
        number: "04",
        title: "先定界面",
        subtitle: "让 AI 先把产品画出来",
        tone: "design",
        icon: "layout",
        chips: ["颜色", "字体", "页面顺序", "每屏重点"],
        cards: ["先确认视觉方向", "再看页面结构", "最后才进入代码"],
        footer: "界面不清，代码也会跑偏",
      }}
    />
  );
};

export default Scene006;
