'use client';

import * as React from 'react';
import { useRouter } from 'next/navigation';
import {
  Calculator,
  Calendar,
  CreditCard,
  Smile,
  User,
  LayoutDashboard,
  Activity,
  Puzzle,
  Users
} from 'lucide-react';

import {
  CommandDialog,
  CommandEmpty,
  CommandGroup,
  CommandInput,
  CommandItem,
  CommandList,
  CommandSeparator,
} from '@/components/ui/command';

export function CommandMenu() {
  const [open, setOpen] = React.useState(false);
  const router = useRouter();

  React.useEffect(() => {
    const down = (e: KeyboardEvent) => {
      if (e.key === 'k' && (e.metaKey || e.ctrlKey)) {
        e.preventDefault();
        setOpen((open) => !open);
      }
    };

    document.addEventListener('keydown', down);
    return () => document.removeEventListener('keydown', down);
  }, []);

  const runCommand = React.useCallback((command: () => unknown) => {
    setOpen(false);
    command();
  }, []);

  return (
    <>
      <p className="text-sm text-muted-foreground flex items-center">
        <kbd className="pointer-events-none inline-flex h-5 select-none items-center gap-1 rounded border bg-muted px-1.5 font-mono text-[10px] font-medium text-muted-foreground opacity-100 mr-2">
          <span className="text-xs">⌘</span>K
        </kbd>
        Search...
      </p>
      <CommandDialog open={open} onOpenChange={setOpen}>
        <CommandInput placeholder="Type a command or search..." />
        <CommandList>
          <CommandEmpty>No results found.</CommandEmpty>
          <CommandGroup heading="Suggestions">
            <CommandItem onSelect={() => runCommand(() => router.push('/dashboard'))}>
              <LayoutDashboard className="mr-2 h-4 w-4" />
              <span>Dashboard</span>
            </CommandItem>
            <CommandItem onSelect={() => runCommand(() => router.push('/analyze'))}>
              <Activity className="mr-2 h-4 w-4" />
              <span>Analyze Game</span>
            </CommandItem>
            <CommandItem onSelect={() => runCommand(() => router.push('/puzzles'))}>
              <Puzzle className="mr-2 h-4 w-4" />
              <span>Puzzles &amp; Shadow Replay</span>
            </CommandItem>
            <CommandItem onSelect={() => runCommand(() => router.push('/coach-ai'))}>
              <Smile className="mr-2 h-4 w-4" />
              <span>Socratic AI Coach</span>
            </CommandItem>
            <CommandItem onSelect={() => runCommand(() => router.push('/play'))}>
              <Calculator className="mr-2 h-4 w-4" />
              <span>Play vs Stockfish / Live</span>
            </CommandItem>
            <CommandItem onSelect={() => runCommand(() => router.push('/learning'))}>
              <Calendar className="mr-2 h-4 w-4" />
              <span>Learning Center</span>
            </CommandItem>
          </CommandGroup>
          <CommandSeparator />
          <CommandGroup heading="Settings">
            <CommandItem onSelect={() => runCommand(() => router.push('/profile'))}>
              <User className="mr-2 h-4 w-4" />
              <span>Profile</span>
            </CommandItem>
            <CommandItem onSelect={() => runCommand(() => router.push('/coach'))}>
              <Users className="mr-2 h-4 w-4" />
              <span>Coach Tools</span>
            </CommandItem>
            <CommandItem onSelect={() => runCommand(() => router.push('/pricing'))}>
              <CreditCard className="mr-2 h-4 w-4" />
              <span>Billing</span>
            </CommandItem>
          </CommandGroup>
        </CommandList>
      </CommandDialog>
    </>
  );
}
