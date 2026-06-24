import type React from "react";
import { BaseVerticalScene, type Segment } from "./BaseVerticalScene";

const Scene008: React.FC<{ segments: Segment[] }> = ({ segments }) => {
  const beats = segments.map((segment) => segment.relativeStart + segment.relativeDuration);

  return (
    <BaseVerticalScene
      segments={segments}
      config={{
        eyebrow: `步骤六到七 / ${beats.length} beats`,
        number: "06",
        title: "写一块，测一块",
        subtitle: "修 bug 时要给 AI 足够证据",
        tone: "build",
        icon: "bug",
        chips: ["运行", "截图", "报错", "期待结果"],
        cards: ["一次只开发一个模块", "做完马上运行验证", "把问题证据一起发给 AI"],
        footer: "反馈越具体，修改越准确",
      }}
    />
  );
};

export default Scene008;
