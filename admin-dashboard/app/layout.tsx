import type { Metadata } from 'next';
import './globals.css';
import { ToastProvider } from '@/components/common/Toast';

export const metadata: Metadata = {
  title: 'VEO Admin Dashboard',
  description: 'Admin dashboard for VEO Server',
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="ko">
      <body>
        {children}
        <ToastProvider />
      </body>
    </html>
  );
}
