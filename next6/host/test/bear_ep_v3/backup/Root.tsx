import React from "react";
import { Composition, staticFile } from "remotion";
import { MeetingTax, MeetingTaxMeta } from "./compositions/MeetingTax";
import { SignalShort, PilotTimeline } from "./compositions/SignalShort";
import {
  GROK_STATE_REEL_FRAMES,
  GrokStateReel,
} from "./compositions/GrokStateReel";
import {
  KINETIC_TYPE_FRAMES,
  KineticTypeReel,
} from "./compositions/KineticTypeReel";
import { HostShort, loadHostTimeline, type HostShortProps } from "./host";

const FALLBACK_PILOT: PilotTimeline = {
  fps: 30,
  audio: "audio/full_mix.wav",
  title: "회의 세금",
  hook: "주 40시간 중 회의 18시간",
  durationInFrames: 90,
  scenes: [
    {
      id: "hook",
      caption: "주 40h 중 회의 18h",
      title: "회의 세금",
      kind: "slam",
      start: 0,
      end: 3,
      durationInFrames: 90,
      startFrame: 0,
      left: "18h",
      right: "6h",
    },
  ],
};

async function loadTimeline(file: string): Promise<{
  durationInFrames: number;
  fps: number;
  width: number;
  height: number;
  props: { meta: PilotTimeline };
}> {
  const res = await fetch(staticFile(file));
  const json = (await res.json()) as PilotTimeline & {
    width?: number;
    height?: number;
    look?: string;
  };
  const look =
    json.look === "editorial" || json.look === "neon" ? json.look : undefined;
  const meta: PilotTimeline = { ...json, look };
  return {
    durationInFrames: json.durationInFrames,
    fps: json.fps ?? 30,
    width: json.width ?? 1080,
    height: json.height ?? 1920,
    props: { meta },
  };
}

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <Composition
        id="SignalShort"
        component={SignalShort}
        durationInFrames={FALLBACK_PILOT.durationInFrames}
        fps={30}
        width={1080}
        height={1920}
        defaultProps={{ meta: FALLBACK_PILOT }}
        calculateMetadata={async () => loadTimeline("pilot-timeline.json")}
      />
      <Composition
        id="SignalShortC"
        component={SignalShort}
        durationInFrames={90}
        fps={30}
        width={1080}
        height={1920}
        defaultProps={{
          meta: {
            ...FALLBACK_PILOT,
            title: "2시간 → 30분",
            hook: "이 숫자 보면 누르지?",
            formatLeague: "C",
          },
        }}
        calculateMetadata={async () => {
          try {
            return await loadTimeline("pilot-c-timeline.json");
          } catch {
            return {
              durationInFrames: 90,
              fps: 30,
              width: 1080,
              height: 1920,
              props: {
                meta: {
                  ...FALLBACK_PILOT,
                  title: "2시간 → 30분",
                  formatLeague: "C",
                },
              },
            };
          }
        }}
      />
      <Composition
        id="SignalShortPay"
        component={SignalShort}
        durationInFrames={90}
        fps={30}
        width={1080}
        height={1920}
        defaultProps={{
          meta: {
            ...FALLBACK_PILOT,
            title: "월급 300만의 진짜 비용",
            hook: "월급 300만, 회사는 얼마를 쓸까?",
            brand: "STOP SCROLL · 직장 숫자",
            formatLeague: "B",
            level: "v3",
            look: "editorial" as const,
          },
        }}
        calculateMetadata={async () => {
          try {
            return await loadTimeline("pilot-pay-timeline.json");
          } catch {
            return {
              durationInFrames: 90,
              fps: 30,
              width: 1080,
              height: 1920,
              props: {
                meta: {
                  ...FALLBACK_PILOT,
                  title: "월급 300만의 진짜 비용",
                  brand: "STOP SCROLL · 직장 숫자",
                  formatLeague: "B",
                  level: "v3",
                  look: "editorial" as const,
                },
              },
            };
          }
        }}
      />
      <Composition
        id="SignalShortAdEn"
        component={SignalShort}
        durationInFrames={90}
        fps={30}
        width={1080}
        height={1920}
        defaultProps={{
          meta: {
            ...FALLBACK_PILOT,
            title: "Hand work to Grok Bot",
            hook: "Grok Bot. Your always-on team.",
            brand: "STOP SCROLL · GROK BOT",
            formatLeague: "B",
            level: "ad",
            look: "editorial" as const,
          },
        }}
        calculateMetadata={async () => {
          try {
            return await loadTimeline("pilot-ad-en-timeline.json");
          } catch {
            return {
              durationInFrames: 90,
              fps: 30,
              width: 1080,
              height: 1920,
              props: {
                meta: {
                  ...FALLBACK_PILOT,
                  title: "Hand work to Grok Bot",
                  brand: "STOP SCROLL · GROK BOT",
                  formatLeague: "B",
                  level: "ad",
                  look: "editorial" as const,
                },
              },
            };
          }
        }}
      />
      <Composition
        id="GrokStateReel"
        component={GrokStateReel}
        durationInFrames={GROK_STATE_REEL_FRAMES}
        fps={30}
        width={1080}
        height={1920}
      />
      <Composition
        id="KineticTypeReel"
        component={KineticTypeReel}
        durationInFrames={KINETIC_TYPE_FRAMES}
        fps={30}
        width={1080}
        height={1920}
      />
      <Composition
        id="SignalShortE2E"
        component={SignalShort}
        durationInFrames={960}
        fps={30}
        width={1080}
        height={1920}
        defaultProps={{
          meta: {
            ...FALLBACK_PILOT,
            title: "E2E Short",
            hook: "E2E pipeline",
            look: "editorial" as const,
            audio: "audio/e2e-silence.wav",
            durationInFrames: 960,
          },
        }}
        calculateMetadata={async () => {
          // Pipeline always syncs the active pilot into e2e-timeline.json
          try {
            return await loadTimeline("e2e-timeline.json");
          } catch {
            return {
              durationInFrames: 960,
              fps: 30,
              width: 1080,
              height: 1920,
              props: {
                meta: {
                  ...FALLBACK_PILOT,
                  title: "E2E Short",
                  look: "editorial" as const,
                  audio: "audio/e2e-silence.wav",
                  durationInFrames: 960,
                },
              },
            };
          }
        }}
      />
      <Composition
        id="MeetingTax"
        component={MeetingTax}
        durationInFrames={90}
        fps={30}
        width={1080}
        height={1920}
        defaultProps={{
          meta: { fps: 30, audio: "audio/full.wav", scenes: [] },
        }}
        calculateMetadata={async () => {
          try {
            const res = await fetch(staticFile("meeting-tax.json"));
            const json = (await res.json()) as MeetingTaxMeta & {
              durationInFrames: number;
              width?: number;
              height?: number;
            };
            return {
              durationInFrames: json.durationInFrames,
              fps: json.fps ?? 30,
              width: json.width ?? 1080,
              height: json.height ?? 1920,
              props: { meta: json },
            };
          } catch {
            return { durationInFrames: 90, fps: 30, width: 1080, height: 1920 };
          }
        }}
      />
      <Composition
        id="HostShort"
        component={HostShort}
        durationInFrames={630}
        fps={30}
        width={1080}
        height={1200}
        defaultProps={{ timeline: "host/demo/timeline.json" } as HostShortProps}
        calculateMetadata={async ({ props }) => loadHostTimeline(props.timeline)}
      />
      <Composition
        id="HostShortDemo"
        component={HostShort}
        durationInFrames={630}
        fps={30}
        width={1080}
        height={1200}
        defaultProps={{ timeline: "host/demo/timeline.json" } as HostShortProps}
        calculateMetadata={async () => loadHostTimeline("host/demo/timeline.json")}
      />
    </>
  );
};
