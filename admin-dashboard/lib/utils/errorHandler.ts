// lib/utils/errorHandler.ts
import { AxiosError } from 'axios';
import { toast } from 'sonner';

export function handleApiError(error: unknown) {
  if (error instanceof AxiosError) {
    const message = error.response?.data?.message || error.message;
    const statusCode = error.response?.status;

    if (statusCode === 401) {
      toast.error('인증이 필요합니다. 다시 로그인해주세요');
    } else if (statusCode === 403) {
      toast.error('접근 권한이 없습니다');
    } else if (statusCode === 404) {
      toast.error('요청한 항목을 찾을 수 없습니다');
    } else if (statusCode === 400) {
      toast.error(`입력값이 유효하지 않습니다: ${message}`);
    } else if (statusCode === 500) {
      toast.error('서버 오류가 발생했습니다. 관리자에게 문의하세요');
    } else {
      toast.error(message || '오류가 발생했습니다');
    }
  } else {
    toast.error('예상치 못한 오류가 발생했습니다');
  }
}
