/** M2 — DTO używają JSON i nazw camelCase; znaczniki czasu są liczbami. */
export type Role = "guest" | "participant" | "organizer" | "administrator";
export interface UserDto {
  id?: number;
  username: string;
  email?: string;
  name?: string;
  surname?: string;
  profileUrl?: string;
  description?: string;
  role?: Role;
}
export interface AuthTokensDto {
  accessToken: string;
  refreshToken: string;
}
export type CategoryDto = string;
export interface EventDto {
  id?: number | string;
  title: string;
  description?: string;
  startTimestamp?: number;
  endTimestamp?: number;
  locationName?: string;
  location?: { lat: number; lon: number };
  category?: string[];
  seating?: number;
  allowUnregistered?: boolean;
  draft?: boolean;
  organizerUserId: number;
  state?: "upcoming" | "active" | "complete" | "canceled";
  attendanceCode?: string;
  organizer?: UserDto;
  registered?: boolean;
  attendanceStatus?: "registered_main" | "registered_reserve" | "canceled";
}
export interface PaginationDto {
  page: number;
  size: number;
  totalItems: number;
  totalPages: number;
  hasNext: boolean;
  hasPrevious: boolean;
}
export interface PageDto<T> {
  data: T[];
  pagination: PaginationDto;
}
export interface AttendanceDto {
  userId?: number;
  user?: Pick<UserDto, "id" | "username" | "name" | "surname">;
  isReserve?: boolean;
  joinTimestamp?: number;
  registerTimestamp?: number;
  attendanceMarked?: boolean;
  name?: string;
  surname?: string;
}
export interface ReportDto {
  totalRegistered: number;
  totalReserve: number;
  totalCanceled: number;
  totalAttended: number;
  unregisteredGuestsAttended?: number;
}
export interface NotificationDto {
  id?: number;
  title: string;
  description?: string;
  timestamp: number;
  read: boolean;
}
export interface ApiErrorDto {
  detail?: string;
  message?: string;
  errors?: Record<string, string>;
}
