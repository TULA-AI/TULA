import Image from "next/image";

export default function Home() {
  return (
    <div className="flex min-h-screen items-center justify-center bg-zinc-50 font-sans dark:bg-black">
      <main className="flex min-h-screen w-full flex-col items-center justify-center py-16 px-4 text-center bg-white dark:bg-black">
        <h1 className="text-6xl font-extrabold tracking-tight text-gray-900 dark:text-zinc-50 sm:text-7xl md:text-8xl">
          TULA
        </h1>
        <p className="mt-4 text-lg font-medium text-gray-600 dark:text-zinc-400 sm:text-xl md:text-2xl max-w-2xl">
          Stop hiring keywords. Start hiring talent.
        </p>
      </main>
    </div>
  );
}
