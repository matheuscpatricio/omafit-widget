/**
 * Pose Landmarker FULL, float16, revisão 1.
 * Arquivo servido em /models/pose_landmarker_full.task (não usamos a URL "latest").
 * Origem: storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_full/float16/1/
 */
export const POSE_LANDMARKER_FILE = 'pose_landmarker_full.task';
export const POSE_LANDMARKER_REVISION = 'pose_landmarker_full/float16/1';

export function poseLandmarkerModelUrl(): string {
  const origin = typeof self !== 'undefined' && self.location?.origin ? self.location.origin : '';
  const path = `/models/${POSE_LANDMARKER_FILE}`;
  return origin ? `${origin}${path}` : path;
}

export const POSE_LANDMARKER_OPTIONS = {
  runningMode: 'IMAGE' as const,
  numPoses: 1,
  minPoseDetectionConfidence: 0.5,
  minPosePresenceConfidence: 0.5,
  minTrackingConfidence: 0.5,
  outputSegmentationMasks: true,
};
