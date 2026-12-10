import { headers } from "next/headers";
import { NextResponse } from "next/server";
import { prisma } from "@/lib/prisma";
import Stripe from "stripe";

const stripe = new Stripe(process.env.STRIPE_SECRET_KEY || "dummy_key_for_build");

const webhookSecret = process.env.STRIPE_WEBHOOK_SECRET;

export async function POST(req: Request) {
  const body = await req.text();
  const headersList = await headers();
  const signature = headersList.get("Stripe-Signature") as string;

  let event: Stripe.Event;

  try {
    event = stripe.webhooks.constructEvent(
      body,
      signature,
      webhookSecret as string
    );
  } catch (error: unknown) {
    const message = error instanceof Error ? error.message : "Unknown webhook error";
    console.error("[WEBHOOK_ERROR]", message);
    return new NextResponse(`Webhook Error: ${message}`, { status: 400 });
  }

  const session = event.data.object as Stripe.Checkout.Session;

  const getPeriodEnd = (sub: Stripe.Subscription) => {
    const periodEnd = (sub as unknown as { current_period_end?: number }).current_period_end;
    return periodEnd ? new Date(periodEnd * 1000) : new Date();
  };

  if (event.type === "checkout.session.completed") {
    const subscription = await stripe.subscriptions.retrieve(
      session.subscription as string
    );

    if (!session?.metadata?.userId) {
      return new NextResponse("User id is required in metadata", { status: 400 });
    }

    await prisma.subscription.upsert({
      where: { userId: session.metadata.userId },
      create: {
        userId: session.metadata.userId,
        stripeSubscriptionId: subscription.id,
        stripeCustomerId: subscription.customer as string,
        plan: "pro", // Determine based on price/product ID in a real app
        status: subscription.status,
        currentPeriodEnd: getPeriodEnd(subscription),
      },
      update: {
        stripeSubscriptionId: subscription.id,
        stripeCustomerId: subscription.customer as string,
        plan: "pro",
        status: subscription.status,
        currentPeriodEnd: getPeriodEnd(subscription),
      },
    });
  }

  if (event.type === "invoice.payment_succeeded") {
    const subscription = await stripe.subscriptions.retrieve(
      session.subscription as string
    );

    await prisma.subscription.update({
      where: {
        stripeSubscriptionId: subscription.id,
      },
      data: {
        plan: "pro",
        status: subscription.status,
        currentPeriodEnd: getPeriodEnd(subscription),
      },
    });
  }

  return new NextResponse(null, { status: 200 });
}
