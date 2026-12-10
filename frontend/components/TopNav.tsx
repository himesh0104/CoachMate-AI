'use client';

import { Button } from '@/components/ui/button';
import { Menu } from 'lucide-react';
import { CommandMenu } from './CommandMenu';

export function TopNav({ toggleSidebar }: { toggleSidebar: () => void }) {
  return (
    <header className="flex items-center justify-between px-6 py-4 border-b bg-card">
      <div className="flex items-center">
        <Button variant="ghost" size="icon" onClick={toggleSidebar} className="md:hidden mr-4">
          <Menu className="h-5 w-5" />
        </Button>
      </div>
      <div className="flex items-center space-x-4">
        <div className="hidden sm:flex items-center justify-center bg-muted/50 rounded-full px-4 py-1.5 border hover:bg-muted cursor-pointer" onClick={() => {
          document.dispatchEvent(new KeyboardEvent('keydown', { key: 'k', ctrlKey: true, metaKey: true }));
        }}>
          <CommandMenu />
        </div>
      </div>
    </header>
  );
}
