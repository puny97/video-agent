export type User = {
  id: string;
  email: string;
  is_active: boolean;
  created_at: string;
};

export type TokenResponse = {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
};

export type LoginRequest = {
  email: string;
  password: string;
};

export type RegisterRequest = {
  email: string;
  password: string;
};

export type VideoStatus =
  | "queued"
  | "processing"
  | "retrying"
  | "completed"
  | "failed";

export type CreateVideoRequest = {
  source: string;
  language: string;
};

export type CreateVideoResponse = {
  video_id: string;
  status: VideoStatus;
  message: string;
};

export type VideoStatusResponse = {
  video_id: string;
  status: VideoStatus;
  result: Record<string, unknown> | null;
  error: string | null;
};

export type VideoChatRequest = {
  question: string;
};

export type VideoChatResponse = {
  video_id: string;
  question: string;
  answer: string;
};

export type ApiErrorResponse = {
  detail:
    | string
    | Array<{
        loc: (string | number)[];
        msg: string;
        type: string;
      }>;
};
