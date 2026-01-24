import type { Metadata } from 'next';
import { Inter } from 'next/font/google';
import './globals.css';
import { Providers } from './providers';

const inter = Inter({ subsets: ['latin'] });

export const metadata: Metadata = {
  title: 'DroidGuard AI v2.0 - Android Security Testing',
  description: 'Autonomous Android application security testing platform',
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body className={inter.className}>
        <Providers>
          <div className="min-h-screen bg-gray-50">
            {/* Header */}
            <header className="bg-white border-b border-gray-200">
              <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
                <div className="flex items-center justify-between h-16">
                  <div className="flex items-center gap-3">
                    <div className="h-8 w-8 bg-blue-600 rounded-lg flex items-center justify-center">
                      <span className="text-white font-bold">D</span>
                    </div>
                    <h1 className="text-xl font-bold">DroidGuard AI</h1>
                    <span className="text-xs text-gray-500">v2.0</span>
                  </div>
                  <nav className="flex gap-6">
                    <a href="/" className="text-gray-700 hover:text-gray-900">
                      Dashboard
                    </a>
                    <a href="/scans" className="text-gray-700 hover:text-gray-900">
                      Scans
                    </a>
                    <a href="/devices" className="text-gray-700 hover:text-gray-900">
                      Devices
                    </a>
                  </nav>
                </div>
              </div>
            </header>

            {/* Main Content */}
            <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
              {children}
            </main>

            {/* Footer */}
            <footer className="bg-white border-t border-gray-200 mt-auto">
              <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4">
                <p className="text-sm text-gray-500 text-center">
                  DroidGuard AI v2.0 - Autonomous Android Security Testing
                </p>
              </div>
            </footer>
          </div>
        </Providers>
      </body>
    </html>
  );
}
