import React, { useMemo } from "react";
import { AbsoluteFill, Img, interpolate, Sequence, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { blinkSchedule, camAt } from "./camera";
import { HostLayer } from "./HostLayer";
import { Grade, ParallaxBackground } from "./ParallaxBackground";
import { PropSlot } from "./PropSlot";
import { useEnvelope, useJson } from "./useEnvelope";
import { FADE_FRAMES, type BgMeta, type HostCue, type HostTimeline, type PoseAnchors } from "./types";

export type HostShortProps = { timeline: string; data?: HostTimeline };

/**
 * Silent 1080x1200 picture track for the tall FlipCut short. Subtitles / red [[keyword]] / title bar / CTA / credit
 * and the audio mix stay in the existing ffmpeg renderer (packages/render clip.ts) — this replaces only the
 * PIL crop + kenburns step of build_<slug>_tall.sh.
 */
export const HostShort: React.FC<HostShortProps> = ({ data }) => {
  const anchors = useJson<Record<string, PoseAnchors>>("host/anchors.json");
  const bgs = useJson<Record<string, BgMeta>>("host/bgs.json");
  const manifest = useJson<{ poses: Record<string, { file: string }> }>("host/manifest.json");
  const env = useEnvelope(data?.envelope);
  const { fps, durationInFrames, width, height } = useVideoConfig();
  const blinks = useMemo(() => blinkSchedule(data?.seed ?? 7, durationInFrames, fps), [data?.seed, durationInFrames, fps]);
  if (!data || !anchors || !bgs || !manifest) return <AbsoluteFill style={{ backgroundColor: "#080E22" }} />;
  const cues = data.cues;
  return (
    <AbsoluteFill style={{ backgroundColor: "#080E22" }}>
      {cues.map((cue, i) => {
        const len = cue.end - cue.start;
        const tail = i < cues.length - 1 ? FADE_FRAMES : 0;
        const prevPose = i > 0 ? cues[i - 1].pose : undefined;
        return (
          <Sequence key={i} from={cue.start} durationInFrames={len + tail} name={`cue${i} ${cue.full ? "E0" : `${cue.pose}/${cue.bg}`}`}>
            <CueView
              cue={cue}
              index={i}
              len={len}
              anchors={anchors}
              bgs={bgs}
              poseFile={cue.pose ? manifest.poses[cue.pose]?.file : undefined}
              poseChanged={cue.pose !== prevPose}
              prevBandaids={i > 0 ? cues[i - 1].bandaids ?? 0 : 0}
              bandaidSrc={data.bandaid ?? undefined}
              env={env}
              blinks={blinks}
              mouth={Boolean(data.mouth)}
              width={width}
              height={height}
              fps={fps}
            />
          </Sequence>
        );
      })}
      {data.label ? <Img src={staticFile(data.label)} style={{ position: "absolute", inset: 0, width: "100%", height: "100%" }} /> : null}
    </AbsoluteFill>
  );
};

const CueView: React.FC<{
  cue: HostCue;
  index: number;
  len: number;
  anchors: Record<string, PoseAnchors>;
  bgs: Record<string, BgMeta>;
  poseFile?: string;
  poseChanged: boolean;
  prevBandaids: number;
  bandaidSrc?: string;
  env: (f: number) => number;
  blinks: number[];
  mouth: boolean;
  width: number;
  height: number;
  fps: number;
}> = ({ cue, index, len, anchors, bgs, poseFile, poseChanged, prevBandaids, bandaidSrc, env, blinks, mouth, width, height, fps }) => {
  const frame = useCurrentFrame();
  const abs = cue.start + frame;
  const opacity = index === 0 ? 1 : interpolate(frame, [0, FADE_FRAMES], [0, 1], { extrapolateRight: "clamp" });
  let body: React.ReactNode;
  if (cue.full) {
    const c = camAt(cue.cam ?? "punch", frame, len);
    body = (
      <AbsoluteFill style={{ overflow: "hidden" }}>
        <Img src={staticFile(cue.full)} style={{ width: "100%", height: "100%", objectFit: "cover", transform: `translateX(${c.bgX * 100}%) scale(${c.bgScale})` }} />
      </AbsoluteFill>
    );
  } else {
    const bg = bgs[cue.bg ?? "B10"];
    const an = anchors[cue.pose ?? "P01"];
    if (!bg) throw new Error(`HostShort: unknown bg ${cue.bg}`);
    if (!an || !poseFile) throw new Error(`HostShort: unknown pose ${cue.pose}`);
    const slot = cue.prop ? cue.propSlot ?? "side" : undefined;
    body = (
      <AbsoluteFill>
        <ParallaxBackground bg={bg} frame={frame} len={len} cam={cue.cam} />
        {slot === "side" ? (
          <PropSlot src={cue.prop!} mode="side" frame={frame} fps={fps} width={width} height={height} hostX={bg.hostX} floorY={bg.floorY} hostH={height * (an.heightFrac ?? 0.55)} flip={cue.flip} />
        ) : null}
        <HostLayer
          src={`host/${poseFile}`}
          anchors={an}
          bg={bg}
          frame={frame}
          absFrame={abs}
          len={len}
          fps={fps}
          width={width}
          height={height}
          cam={cue.cam}
          flip={cue.flip}
          poseChanged={poseChanged}
          env={env(abs)}
          blinks={blinks}
          mouth={mouth}
          handProp={slot === "hand" ? cue.prop : undefined}
          bandaids={cue.bandaids}
          prevBandaids={prevBandaids}
          bandaidAt={cue.bandaidAt}
          bandaidSrc={bandaidSrc}
        />
        {slot === "center" ? <PropSlot src={cue.prop!} mode="center" frame={frame} fps={fps} width={width} height={height} /> : null}
      </AbsoluteFill>
    );
  }
  return (
    <AbsoluteFill style={{ opacity }}>
      {body}
      <Grade />
      {cue.dim ? <AbsoluteFill style={{ backgroundColor: "#000", opacity: 1 - cue.dim }} /> : null}
    </AbsoluteFill>
  );
};
