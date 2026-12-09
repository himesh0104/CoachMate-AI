import { Check, Sparkles } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from '@/components/ui/card';
import Link from 'next/link';

export default function PricingPage() {
  const plans = [
    {
      name: "Rookie",
      price: "Free",
      description: "Perfect for casual players looking to improve.",
      features: [
        "1 AI Game Analysis per day",
        "5 Daily Puzzles",
        "Basic skill profile",
        "Community support"
      ],
      buttonText: "Get Started",
      popular: false
    },
    {
      name: "Grandmaster",
      price: "$9.99",
      period: "/month",
      description: "Unlimited AI coaching to skyrocket your ELO.",
      features: [
        "Unlimited AI Game Analysis",
        "Unlimited Daily Puzzles",
        "Advanced skill profile & insights",
        "Interactive AI Chat during analysis",
        "Priority engine resources (faster)"
      ],
      buttonText: "Upgrade to Grandmaster",
      popular: true
    },
    {
      name: "Coach Pro",
      price: "$29.99",
      period: "/month",
      description: "For professional coaches managing students.",
      features: [
        "Everything in Grandmaster",
        "Manage up to 50 students",
        "Live Classroom & Video integration",
        "Assign puzzles and lessons",
        "Track student progress dashboards"
      ],
      buttonText: "Start Coach Trial",
      popular: false
    }
  ];

  return (
    <div className="py-20 px-4 sm:px-6 lg:px-8 max-w-7xl mx-auto">
      
      <div className="text-center max-w-3xl mx-auto mb-16">
        <h1 className="text-4xl font-extrabold tracking-tight sm:text-5xl mb-4">
          Simple, transparent pricing
        </h1>
        <p className="text-xl text-muted-foreground">
          Whether you're pushing for your next rating milestone or coaching the next generation of masters, we have a plan for you.
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-8 max-w-6xl mx-auto">
        {plans.map((plan) => (
          <Card key={plan.name} className={`relative flex flex-col ${plan.popular ? 'border-primary shadow-xl scale-105 z-10' : ''}`}>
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
              <Link href="/dashboard" className="w-full block">
                <Button className="w-full" variant={plan.popular ? 'default' : 'outline'}>
                  {plan.buttonText}
                </Button>
              </Link>
            </CardFooter>
          </Card>
        ))}
      </div>

    </div>
  );
}
