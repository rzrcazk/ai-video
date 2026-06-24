import type React from "react";
import { BaseVerticalScene, type Segment } from "./BaseVerticalScene";

const Scene005: React.FC<{ segments: Segment[] }> = ({ segments }) => {
  const beats = segments.map((segment) => segment.relativeStart + segment.relativeDuration);

  return (
    <BaseVerticalScene
      segments={segments}
      config={{
        eyebrow: `步骤三 / ${beats.length} beats`,
        number: "03",
        title: "拆成小任务",
        subtitle: "一次只让 AI 做一块",
        tone: "process",
        icon: "branch",
        chips: ["登录", "首页", "结果页", "记录"],
        cards: ["大需求先拆开", "每块有独立目标", "做完一块再做下一块"],
        footer: "拆得越小，越容易成功",
      }}
    />
  );
};

export default Scene005;
