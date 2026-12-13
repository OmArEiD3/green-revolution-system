import React from 'react';

interface AppErrorBoundaryState {
  hasError: boolean;
}

export class AppErrorBoundary extends React.Component<
  React.PropsWithChildren,
  AppErrorBoundaryState
> {
  state: AppErrorBoundaryState = { hasError: false };

  static getDerivedStateFromError(): AppErrorBoundaryState {
    return { hasError: true };
  }

  componentDidCatch(error: Error) {
    // Keep diagnostics local to the browser console; never render server data or stack traces.
    console.error('Application view failed to render:', error);
  }

  render() {
    if (!this.state.hasError) {
      return this.props.children;
    }

    return (
      <main
        role="alert"
        aria-live="assertive"
        className="min-h-screen bg-slate-950 text-white flex items-center justify-center p-5"
      >
        <section className="w-full max-w-lg rounded-3xl border border-emerald-400/20 bg-slate-900 p-7 sm:p-9 text-center shadow-2xl">
          <div className="mx-auto mb-5 flex h-14 w-14 items-center justify-center rounded-2xl bg-amber-400/10 text-amber-300 text-2xl">
            !
          </div>
          <h1 className="text-xl sm:text-2xl font-black">تعذر تحميل هذه الشاشة</h1>
          <p className="mt-3 text-sm leading-7 text-slate-300">
            حدث خطأ أثناء عرض الصفحة. أعد تحميل التطبيق، وإذا تكرر الأمر تواصل مع مسؤول النظام.
          </p>
          <button
            type="button"
            onClick={() => window.location.reload()}
            className="mt-6 inline-flex min-h-11 items-center justify-center rounded-xl bg-emerald-400 px-5 py-2.5 text-sm font-black text-emerald-950 transition-colors hover:bg-emerald-300 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-emerald-300"
          >
            إعادة تحميل التطبيق
          </button>
        </section>
      </main>
    );
  }
}
