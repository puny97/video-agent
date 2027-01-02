import { apiRequest } from "@/lib/api";
import type {
  CreateVideoRequest,
  CreateVideoResponse,
  VideoStatusResponse,
} from "@/types/api";

export function createVideo(
  data: CreateVideoRequest,
): Promise<CreateVideoResponse> {
  return apiRequest<CreateVideoResponse>("/videos", {
    method: "POST",
    authenticated: true,
    body: JSON.stringify(data),
  });
}

export function getVideoStatus(videoId: string): Promise<VideoStatusResponse> {
  return apiRequest<VideoStatusResponse>(
    `/videos/${encodeURIComponent(videoId)}/status`,
    { authenticated: true },
  );
}
