import type React from "react";

import Scene001 from "../scenes/Scene001";
import Scene002 from "../scenes/Scene002";
import Scene003 from "../scenes/Scene003";
import Scene004 from "../scenes/Scene004";
import Scene005 from "../scenes/Scene005";
import Scene006 from "../scenes/Scene006";
import Scene007 from "../scenes/Scene007";
import Scene008 from "../scenes/Scene008";
import Scene009 from "../scenes/Scene009";

type Segment = {
  text: string;
  relativeStart: number;
  relativeDuration: number;
};

export type GeneratedSceneItem = {
  start: number;
  duration: number;
  segments: Segment[];
  Component: React.FC<{ segments: Segment[] }>;
};

export const generatedScenes: GeneratedSceneItem[] = [
  {
    start: 0,
    duration: 17000,
    segments: [
            {
                  "text": "很多人以为 Vibe Coding",
                  "relativeStart": 0,
                  "relativeDuration": 2600
            },
            {
                  "text": "就是对 AI 说一句",
                  "relativeStart": 2600,
                  "relativeDuration": 2600
            },
            {
                  "text": "帮我做个 App",
                  "relativeStart": 5200,
                  "relativeDuration": 2600
            },
            {
                  "text": "但真正能做出东西的人",
                  "relativeStart": 7800,
                  "relativeDuration": 3100
            },
            {
                  "text": "不是会写代码",
                  "relativeStart": 10900,
                  "relativeDuration": 3000
            },
            {
                  "text": "而是会把想法讲清楚",
                  "relativeStart": 13900,
                  "relativeDuration": 3100
            }
      ],
    Component: Scene001,
  },
  {
    start: 17000,
    duration: 15800,
    segments: [
            {
                  "text": "你可以把 AI 想成一个",
                  "relativeStart": 0,
                  "relativeDuration": 3000
            },
            {
                  "text": "很快的工程搭子",
                  "relativeStart": 3000,
                  "relativeDuration": 3000
            },
            {
                  "text": "它能写代码 改页面 查问题",
                  "relativeStart": 6000,
                  "relativeDuration": 3000
            },
            {
                  "text": "但它不知道你脑子里的产品",
                  "relativeStart": 9000,
                  "relativeDuration": 3600
            },
            {
                  "text": "到底长什么样",
                  "relativeStart": 12600,
                  "relativeDuration": 3200
            }
      ],
    Component: Scene002,
  },
  {
    start: 32800,
    duration: 16200,
    segments: [
            {
                  "text": "所以第一步不是开写",
                  "relativeStart": 0,
                  "relativeDuration": 2900
            },
            {
                  "text": "而是先聊清楚",
                  "relativeStart": 2900,
                  "relativeDuration": 3600
            },
            {
                  "text": "做给谁用",
                  "relativeStart": 6500,
                  "relativeDuration": 3100
            },
            {
                  "text": "解决什么问题",
                  "relativeStart": 9600,
                  "relativeDuration": 3100
            },
            {
                  "text": "用户点开第一眼看到什么",
                  "relativeStart": 12700,
                  "relativeDuration": 3500
            }
      ],
    Component: Scene003,
  },
  {
    start: 49000,
    duration: 16400,
    segments: [
            {
                  "text": "第二步 把聊天内容",
                  "relativeStart": 0,
                  "relativeDuration": 3200
            },
            {
                  "text": "沉淀成需求文档",
                  "relativeStart": 3200,
                  "relativeDuration": 3200
            },
            {
                  "text": "不要只写高级一点",
                  "relativeStart": 6400,
                  "relativeDuration": 3200
            },
            {
                  "text": "要写页面 按钮 输入 输出",
                  "relativeStart": 9600,
                  "relativeDuration": 3400
            },
            {
                  "text": "还有异常情况",
                  "relativeStart": 13000,
                  "relativeDuration": 3400
            }
      ],
    Component: Scene004,
  },
  {
    start: 65400,
    duration: 12600,
    segments: [
            {
                  "text": "第三步 把需求拆小",
                  "relativeStart": 0,
                  "relativeDuration": 3100
            },
            {
                  "text": "登录是一块",
                  "relativeStart": 3100,
                  "relativeDuration": 3300
            },
            {
                  "text": "首页是一块",
                  "relativeStart": 6400,
                  "relativeDuration": 2800
            },
            {
                  "text": "生成结果也是一块",
                  "relativeStart": 9200,
                  "relativeDuration": 3400
            }
      ],
    Component: Scene005,
  },
  {
    start: 78000,
    duration: 12900,
    segments: [
            {
                  "text": "第四步 先定界面",
                  "relativeStart": 0,
                  "relativeDuration": 3000
            },
            {
                  "text": "颜色 字体 页面顺序",
                  "relativeStart": 3000,
                  "relativeDuration": 3400
            },
            {
                  "text": "每一屏重点是什么",
                  "relativeStart": 6400,
                  "relativeDuration": 3400
            },
            {
                  "text": "先让 AI 画清楚",
                  "relativeStart": 9800,
                  "relativeDuration": 3100
            }
      ],
    Component: Scene006,
  },
  {
    start: 90900,
    duration: 13000,
    segments: [
            {
                  "text": "第五步 再做代码设计",
                  "relativeStart": 0,
                  "relativeDuration": 3100
            },
            {
                  "text": "前端放什么",
                  "relativeStart": 3100,
                  "relativeDuration": 3200
            },
            {
                  "text": "后端管什么",
                  "relativeStart": 6300,
                  "relativeDuration": 3000
            },
            {
                  "text": "数据和接口怎么连",
                  "relativeStart": 9300,
                  "relativeDuration": 3700
            }
      ],
    Component: Scene007,
  },
  {
    start: 103900,
    duration: 23500,
    segments: [
            {
                  "text": "第六步 按模块写代码",
                  "relativeStart": 0,
                  "relativeDuration": 3300
            },
            {
                  "text": "一次只做一块",
                  "relativeStart": 3300,
                  "relativeDuration": 3300
            },
            {
                  "text": "做完就运行 截图 指出问题",
                  "relativeStart": 6600,
                  "relativeDuration": 3600
            },
            {
                  "text": "最后一步 反复修 bug",
                  "relativeStart": 10200,
                  "relativeDuration": 3200
            },
            {
                  "text": "把报错 截图 期待结果",
                  "relativeStart": 13400,
                  "relativeDuration": 3600
            },
            {
                  "text": "一起丢给 AI",
                  "relativeStart": 17000,
                  "relativeDuration": 3100
            },
            {
                  "text": "它才知道怎么改",
                  "relativeStart": 20100,
                  "relativeDuration": 3400
            }
      ],
    Component: Scene008,
  },
  {
    start: 127400,
    duration: 24600,
    segments: [
            {
                  "text": "所以 Vibe Coding 的重点",
                  "relativeStart": 0,
                  "relativeDuration": 3400
            },
            {
                  "text": "不是许愿",
                  "relativeStart": 3400,
                  "relativeDuration": 3200
            },
            {
                  "text": "而是表达 拆分 验证",
                  "relativeStart": 6600,
                  "relativeDuration": 3600
            },
            {
                  "text": "你不会写代码也可以开始",
                  "relativeStart": 10200,
                  "relativeDuration": 3400
            },
            {
                  "text": "但要把需求说清楚",
                  "relativeStart": 13600,
                  "relativeDuration": 3600
            },
            {
                  "text": "记住这 7 个字",
                  "relativeStart": 17200,
                  "relativeDuration": 3400
            },
            {
                  "text": "先说清 再让 AI 写",
                  "relativeStart": 20600,
                  "relativeDuration": 4000
            }
      ],
    Component: Scene009,
  },
];

export const totalDurationInFrames = 4560;
