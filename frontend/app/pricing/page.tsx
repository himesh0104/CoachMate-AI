'use client';

import { useState } from 'react';
import { useRouter } from 'next/navigation';
import { Check, Loader2, Sparkles } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from '@/components/ui/card';

export default function PricingPage() {
  const router = useRouter();
  const [loadingPlan, setLoadingPlan] = useState<string | null>(null);
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');

  const plans = [
    {
      id: 'free',
      name: 'Rookie',
      price: 'Free',
      description: 'Perfect for casual players looking to improve.',
      features: [
        '1 AI Game Analysis per day',
        '5 Daily Puzzles',
        'Basic skill profile',
        'Community support',
      ],
      buttonText: 'Continue Free',
      popular: false,
    },
    {
      id: 'pro',
      name: 'Grandmaster',
      price: '$9.99',
      period: '/month',
      description: 'Unlimited AI coaching to skyrocket your ELO.',
      features: [
        'Unlimited AI Game Analysis',
        'Unlimited SM-2 & Shadow Replay Drills',
        '6-Axis Cognitive Chess DNA insights',
        'Interactive Socratic AI Coach',
        'Priority Stockfish MultiPV resources',
      ],
      buttonText: 'Upgrade to Grandmaster',
      popular: true,
    },
    {
      id: 'coach',
      name: 'Coach Pro',
      price: '$29.99',
      period: '/month',
      description: 'For professional coaches managing students.',
      features: [
        'Everything in Grandmaster',
        'Manage up to 50 students',
        'Live Classroom & Board Drawer',
        'Assign puzzles and lessons',
        'Track student progress dashboards',
      ],
      buttonText: 'Start Coach Trial',
      popular: false,
    },
  ];

  const handleSelectPlan = async (planId: string) => {
    if (planId === 'free') {
      router.push('/dashboard');
      return;
    }

    setLoadingPlan(planId);
    setError('');
    setMessage('');
    try {
      const res = await fetch('/api/backend/api/payments/upgrade', {
        method: 'POST',
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        throw new Error(data.detail || 'Could not activate plan');
      }
      setMessage(data.message || 'Plan activated!');
      setTimeout(() => router.push('/dashboard'), 900);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Upgrade failed');
    } finally {
      setLoadingPlan(null);
    }
  };

  return (
    <div className="py-12 px-4 sm:px-6 lg:px-8 max-w-7xl mx-auto">
      <div className="text-center max-w-3xl mx-auto mb-12">
        <h1 className="text-4xl font-extrabold tracking-tight sm:text-5xl mb-4">
          Simple, transparent pricing
        </h1>
        <p className="text-lg text-muted-foreground">
          Whether you&apos;re pushing for your next rating milestone or coaching the next generation of masters, we have a plan for you.
        </p>
      </div>

      {message && (
        <div className="max-w-xl mx-auto mb-8 p-4 rounded-xl bg-emerald-500/10 border border-emerald-500/30 text-emerald-600 dark:text-emerald-400 text-sm text-center font-medium">
          {message}
        </div>
      )}

      {error && (
        <div className="max-w-xl mx-auto mb-8 p-4 rounded-xl bg-destructive/10 border border-destructive/30 text-destructive text-sm text-center font-medium">
          {error}
        </div>
      )}

      <div className="grid grid-cols-1 md:grid-cols-3 gap-8 max-w-6xl mx-auto">
        {plans.map((plan) => (
          <Card key={plan.name} className={`relative flex flex-col ${plan.popular ? 'border-primary shadow-xl md:scale-105 z-10' : ''}`}>
            {plan.popular && (
              <div className="absolute top-0 left-1/2 -translate-x-1/2 -translate-y-1/2">
                <span className="bg-primary text-primary-foreground text-xs font-bold uppercase tracking-wider py-1 px-3 rounded-full flex items-center">
                  <Sparkles className="w-3 h-3 mr-1" /> Most Popular
                </span>
              </div>
            )}
            <CardHeader>
              <CardTitle className="text-2xl">{plan.name}</CardTitle>
              <CardDescription>{plan.description}</CardDescription>
            </CardHeader>
            <CardContent className="flex-1">
              <div className="mb-6">
                <span className="text-4xl font-extrabold">{plan.price}</span>
                {plan.period && <span className="text-muted-foreground font-medium">{plan.period}</span>}
              </div>
              <ul className="space-y-3">
                {plan.features.map((feature, i) => (
                  <li key={i} className="flex items-start">
                    <Check className="w-5 h-5 text-emerald-500 shrink-0 mr-3" />
                    <span className="text-sm">{feature}</span>
                  </li>
                ))}
              </ul>
            </CardContent>
            <CardFooter>
              <Button
                className="w-full"
                variant={plan.popular ? 'default' : 'outline'}
                disabled={loadingPlan !== null}
                onClick={() => handleSelectPlan(plan.id)}
              >
                {loadingPlan === plan.id && <Loader2 className="w-4 h-4 mr-2 animate-spin" />}
                {plan.buttonText}
              </Button>
            </CardFooter>
          </Card>
        ))}
      </div>
    </div>
  );
}
