"use client";

import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { signOut } from "next-auth/react";
import { 
  LayoutDashboard, 
  Play, 
  Activity, 
  Puzzle, 
  Users, 
  User,
  LogOut,
  Swords,
  Bot,
  BookOpen,
  X
} from 'lucide-react';
import { ThemeToggle } from './ThemeToggle';
import { Button } from './ui/button';

export default function Sidebar({ isOpen, setIsOpen }: { isOpen?: boolean, setIsOpen?: (v: boolean) => void }) {
  const pathname = usePathname();

  const handleLogout = () => {
    signOut({ callbackUrl: '/' });
  };

  const navItems = [
    { name: 'Dashboard', href: '/dashboard', icon: LayoutDashboard },
    { name: 'Play', href: '/play', icon: Play },
    { name: 'Analyze', href: '/analyze', icon: Activity },
    { name: 'Puzzles', href: '/puzzles', icon: Puzzle },
    { name: 'AI Coach', href: '/coach-ai', icon: Bot },
    { name: 'Learning', href: '/learning', icon: BookOpen },
    { name: 'Coach Tools', href: '/coach', icon: Users },
    { name: 'Profile', href: '/profile', icon: User },
  ];

  return (
    <>
      {/* Mobile overlay */}
      {isOpen && (
        <div 
          className="fixed inset-0 z-40 bg-background/80 backdrop-blur-sm md:hidden"
          onClick={() => setIsOpen?.(false)}
        />
      )}

      {/* Sidebar */}
      <div className={`fixed inset-y-0 left-0 z-50 w-64 bg-card border-r flex flex-col transition-transform duration-300 md:relative md:translate-x-0 ${isOpen ? 'translate-x-0' : '-translate-x-full'}`}>
        <div className="flex items-center justify-between h-20 border-b px-4">
          <div className="flex items-center justify-center w-full md:justify-start">
            <Swords className="w-8 h-8 mr-2 text-primary" />
            <h1 className="text-xl font-bold tracking-wider uppercase text-foreground">ChessNova</h1>
          </div>
          <Button variant="ghost" size="icon" className="md:hidden" onClick={() => setIsOpen?.(false)}>
            <X className="h-5 w-5" />
          </Button>
        </div>
        
        <nav className="flex-1 px-4 py-6 space-y-2 overflow-y-auto">
          {navItems.map((item) => {
            const isActive = pathname.startsWith(item.href);
            const Icon = item.icon;
            return (
              <Link
                key={item.name}
                href={item.href}
                onClick={() => setIsOpen?.(false)}
                className={`flex items-center px-4 py-3 rounded-xl transition-colors duration-200 ${
                  isActive 
                    ? 'bg-primary text-primary-foreground shadow' 
                    : 'text-muted-foreground hover:bg-accent hover:text-accent-foreground'
                }`}
              >
                <Icon className={`w-5 h-5 mr-3 ${isActive ? 'text-primary-foreground' : 'text-muted-foreground'}`} />
                <span className="font-medium">{item.name}</span>
              </Link>
            );
          })}
        </nav>
        
        <div className="p-4 border-t space-y-2">
          <ThemeToggle />
          <button
            onClick={handleLogout}
            className="flex items-center w-full px-4 py-3 text-muted-foreground rounded-xl hover:bg-destructive hover:text-destructive-foreground transition-colors duration-200"
          >
            <LogOut className="w-5 h-5 mr-3" />
            <span className="font-medium">Logout</span>
          </button>
        </div>
      </div>
    </>
  );
}
