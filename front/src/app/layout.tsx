import type { Metadata } from "next";
import { Inter, Space_Grotesk, JetBrains_Mono } from "next/font/google";
import "./globals.css";
import { Navbar } from "@/components/Navbar";

const inter = Inter({
  subsets: ["latin"],
  variable: "--font-inter",
});

const spaceGrotesk = Space_Grotesk({
  subsets: ["latin"],
  variable: "--font-space-grotesk",
});

const jetbrainsMono = JetBrains_Mono({
  subsets: ["latin"],
  variable: "--font-jetbrains-mono",
});

export const metadata: Metadata = {
  title: "AI-Adaptive Onboarding",
  description: "Dynamically generates personalized learning pathways",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="dark">
      <body
        className={`${inter.variable} ${spaceGrotesk.variable} ${jetbrainsMono.variable} antialiased text-text-main bg-background min-h-screen relative`}
      >
        {/* Ambient background glows */}
        <div className="fixed pointer-events-none -top-[20%] -left-[10%] h-[60vh] w-[60vw] rounded-full bg-accent/10 blur-[130px] z-0" />
        <div className="fixed pointer-events-none top-[60%] right-[0%] h-[50vh] w-[50vw] rounded-full bg-primary/10 blur-[130px] z-0" />
        
        <Navbar />
        <main className="relative z-10 w-full min-h-screen flex flex-col items-center p-6 sm:p-12 pt-24">
          <div className="w-full max-w-7xl flex flex-col items-center">
            {children}
          </div>
        </main>
      </body>
    </html>
  );
}
