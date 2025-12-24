import useSWR from 'swr';
import api from '@/lib/api/client';

const fetcher = (url: string) => api.get(url).then((res) => res.data);

export function useApi<T>(url: string | null, options?: any) {
  const { data, error, isLoading, mutate } = useSWR<T>(url, fetcher, {
    revalidateOnFocus: false,
    ...options,
  });

  return {
    data,
    error,
    isLoading,
    mutate,
  };
}
