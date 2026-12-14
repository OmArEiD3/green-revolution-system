import React, { useState, useEffect } from 'react';
import { Users, DollarSign, ReceiptText, TrendingUp, CheckCircle2, Clock, ShieldCheck, ArrowRight, Zap, CalendarPlus, Building2, Compass } from 'lucide-react';
import { DashboardData } from '../types';
import { reportsApi } from '../api/client';

interface DashboardViewProps {
  year: number;
  month: number;
  onNavigateTab: (tab: string) => void;
  onOpenAddMember: () => void;
  onOpenAddPractice: () => void;
  onOpenRecordPayment: () => void;
  onOpenAddExpense: () => void;
}

export const DashboardView: React.FC<DashboardViewProps> = ({
  year,
  month,
  onNavigateTab,
  onOpenAddMember,
  onOpenAddPractice,
  onOpenRecordPayment,
  onOpenAddExpense,
}) => {
  const [data, setData] = useState<DashboardData | null>(null);
  const [loading, setLoading] = useState(true);

  const fetchDashboard = () => {
    setLoading(true);
    reportsApi
      .dashboard(year, month)
      .then(setData)
      .catch(console.error)
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    fetchDashboard();
  }, [year, month]);

  const monthNames = [
    '', 'يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو',
    'يوليو', 'أغسطس', 'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر'
  ];

  const totalReq = Number(data?.collections.total_required || 0);
  const totalPaid = Number(data?.collections.total_paid || 0);
  const collectionPercentage = totalReq > 0 ? Math.min(100, Math.round((totalPaid / totalReq) * 100)) : 0;

  if (loading && !data) {
    return (
      <div className="space-y-5 animate-fade-in">
        <div className="h-52 sm:h-60 rounded-3xl skeleton-shimmer" />
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 sm:gap-4">
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="h-32 rounded-3xl skeleton-shimmer" />
          ))}
          <div className="col-span-2 lg:col-span-4 h-24 rounded-3xl skeleton-shimmer" />
        </div>
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          <div className="h-44 rounded-3xl skeleton-shimmer" />
          <div className="h-44 rounded-3xl skeleton-shimmer" />
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6 animate-slide-up">
      {/* 3D Executive Spatial Hero Card */}
      <div className="relative overflow-hidden rounded-[2rem] hero-3d-obsidian p-6 sm:p-8 text-white">
        {/* Architectural 3D grid & floating ambient light spheres */}
        <div className="absolute inset-0 bg-spatial-grid opacity-55 pointer-events-none" />
        <div className="absolute -top-24 -left-24 w-80 h-80 bg-emerald-500/20 rounded-full blur-3xl pointer-events-none animate-pulse-glow" />
        <div className="absolute -bottom-24 -right-24 w-80 h-80 bg-amber-400/12 rounded-full blur-3xl pointer-events-none" />

        <div className="relative z-10 flex flex-col lg:flex-row lg:items-center justify-between gap-6">
          <div className="space-y-3.5 max-w-2xl">
            <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-white/10 border border-emerald-400/30 text-emerald-200 text-xs font-bold shadow-inner backdrop-blur-md">
              <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse shadow-[0_0_8px_#34d399]" />
              <span>منظومة الثورة الخضراء الميدانية</span>
              <span className="text-amber-300">•</span>
              <span className="text-amber-200 font-black">{monthNames[month]} {year}</span>
            </div>

            <h1 className="text-2xl sm:text-3xl lg:text-4xl font-black tracking-tight text-white leading-tight drop-shadow">
              لوحة المتابعة والتحصيل الفوري
            </h1>

            <p className="text-xs sm:text-sm text-emerald-100/80 font-medium leading-relaxed">
              تحكم كامل في ممارسات الكهرباء للشوارع (1 إلى 20)، تحديد القيم الشهرية المتغيرة، وتوثيق التحصيل والإيصالات بدقة متناهية.
            </p>

            {/* 3D Extruded Collection Progress Meter */}
            <div className="pt-2">
              <div className="flex items-center justify-between text-xs font-bold text-emerald-100/90 mb-2">
                <span className="flex items-center gap-1.5">
                  <Zap className="w-3.5 h-3.5 text-amber-300" />
                  نسبة إنجاز التحصيل لهذا الشهر
                </span>
                <span className="text-emerald-300 font-black text-sm tabular-nums bg-emerald-500/15 px-2.5 py-0.5 rounded-full border border-emerald-400/25">
                  {collectionPercentage}%
                </span>
              </div>
              <div className="w-full h-4 progress-3d-track rounded-full overflow-hidden p-0.5">
                <div
                  className="h-full progress-3d-fill rounded-full transition-all duration-1000"
                  style={{ width: `${collectionPercentage}%` }}
                />
              </div>
            </div>
          </div>

          {/* 3D Tactile Quick Actions Cluster */}
          <div className="grid grid-cols-2 lg:flex lg:flex-col gap-2.5 sm:gap-3 lg:min-w-[250px]">
            <button
              onClick={onOpenRecordPayment}
              className="col-span-2 sm:col-span-1 flex items-center justify-center gap-2 px-5 py-3.5 rounded-2xl btn-3d-primary text-white font-black text-xs sm:text-sm cursor-pointer"
            >
              <DollarSign className="w-4 h-4 stroke-[3]" />
              <span>+ تسجيل دفعة تحصيل</span>
            </button>

            <button
              onClick={onOpenAddPractice}
              className="col-span-2 sm:col-span-1 flex items-center justify-center gap-2 px-4 py-3 rounded-2xl btn-3d-gold font-black text-xs sm:text-sm cursor-pointer"
            >
              <CalendarPlus className="w-4 h-4 stroke-[2.5]" />
              <span>+ إضافة ممارسة لعضو</span>
            </button>

            <div className="col-span-2 grid grid-cols-3 gap-2 w-full">
              <button
                onClick={onOpenAddMember}
                className="flex items-center justify-center gap-1.5 px-2.5 py-2.5 rounded-2xl bg-white/10 hover:bg-white/20 text-white font-bold text-xs border border-white/15 shadow-inner backdrop-blur-md active:scale-95 transition-all cursor-pointer"
              >
                <Users className="w-3.5 h-3.5 text-emerald-300 shrink-0" />
                <span>+ عضو</span>
              </button>

              <button
                onClick={onOpenAddExpense}
                className="flex items-center justify-center gap-1.5 px-2.5 py-2.5 rounded-2xl bg-white/10 hover:bg-white/20 text-white font-bold text-xs border border-white/15 shadow-inner backdrop-blur-md active:scale-95 transition-all cursor-pointer"
              >
                <ReceiptText className="w-3.5 h-3.5 text-amber-300 shrink-0" />
                <span>+ مصروف</span>
              </button>

              <button
                onClick={() => onNavigateTab('map')}
                className="flex items-center justify-center gap-1.5 px-2.5 py-2.5 rounded-2xl bg-emerald-400/20 hover:bg-emerald-400/30 text-emerald-200 font-bold text-xs border border-emerald-400/30 shadow-inner backdrop-blur-md active:scale-95 transition-all cursor-pointer"
              >
                <Compass className="w-3.5 h-3.5 text-emerald-300 shrink-0" />
                <span>الخريطة</span>
              </button>
            </div>
          </div>
        </div>
      </div>

      {/* 3D KPI Cards Grid */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3.5 sm:gap-4">
        {/* Total Members */}
        <div
          onClick={() => onNavigateTab('members')}
          className="surface-3d surface-3d-hover p-4 sm:p-5 rounded-3xl cursor-pointer group flex flex-col justify-between"
        >
          <div>
            <div className="flex items-center justify-between mb-2.5">
              <span className="text-xs font-bold text-slate-500">إجمالي الأعضاء</span>
              <div className="w-10 h-10 sm:w-11 sm:h-11 rounded-2xl icon-3d-emerald flex items-center justify-center group-hover:scale-110 transition-transform duration-300">
                <Users className="w-5 h-5" />
              </div>
            </div>
            <div className="text-2xl sm:text-3xl font-black text-slate-900 tracking-tight tabular-nums">
              {data?.members.total_members || 0}
              <span className="text-xs font-semibold text-slate-400 mr-1.5">عضو</span>
            </div>
          </div>

          <div className="mt-3 pt-2.5 border-t border-slate-200/70 flex items-center justify-between text-[11px] font-bold text-emerald-700 group-hover:text-emerald-900">
            <span>تصفح الشوارع 1 - 20</span>
            <ArrowRight className="w-3.5 h-3.5 rotate-180 group-hover:-translate-x-1 transition-transform" />
          </div>
        </div>

        {/* Total Commercial Entities */}
        <div
          onClick={() => onNavigateTab('commercial')}
          className="surface-3d surface-3d-hover p-4 sm:p-5 rounded-3xl cursor-pointer group flex flex-col justify-between"
        >
          <div>
            <div className="flex items-center justify-between mb-2.5">
              <span className="text-xs font-bold text-slate-500">الجهات التجارية</span>
              <div className="w-10 h-10 sm:w-11 sm:h-11 rounded-2xl icon-3d-indigo flex items-center justify-center group-hover:scale-110 transition-transform duration-300">
                <Building2 className="w-5 h-5" />
              </div>
            </div>
            <div className="text-2xl sm:text-3xl font-black text-slate-900 tracking-tight tabular-nums">
              {data?.members.total_commercial || 0}
              <span className="text-xs font-semibold text-slate-400 mr-1.5">جهة</span>
            </div>
          </div>

          <div className="mt-3 pt-2.5 border-t border-slate-200/70 flex items-center justify-between text-[11px] font-bold text-indigo-700 group-hover:text-indigo-900">
            <span>عرض الدليل التجاري</span>
            <ArrowRight className="w-3.5 h-3.5 rotate-180 group-hover:-translate-x-1 transition-transform" />
          </div>
        </div>

        {/* Total Collected */}
        <div
          onClick={() => onNavigateTab('collections')}
          className="surface-3d surface-3d-hover p-4 sm:p-5 rounded-3xl cursor-pointer group flex flex-col justify-between"
        >
          <div>
            <div className="flex items-center justify-between mb-2.5">
              <span className="text-xs font-bold text-slate-500">إجمالي المحصل</span>
              <div className="w-10 h-10 sm:w-11 sm:h-11 rounded-2xl icon-3d-teal flex items-center justify-center group-hover:scale-110 transition-transform duration-300">
                <TrendingUp className="w-5 h-5" />
              </div>
            </div>
            <div className="text-xl sm:text-3xl font-black text-emerald-800 tracking-tight tabular-nums">
              {data?.collections.total_paid || '0.00'}
              <span className="text-xs font-semibold text-slate-400 mr-1.5">ج.م</span>
            </div>
          </div>

          <div className="mt-3 pt-2.5 border-t border-slate-200/70 flex items-center justify-between text-[11px] text-slate-500">
            <span>المطلوب: <strong className="text-slate-800 tabular-nums">{data?.collections.total_required || '0.00'}</strong></span>
            <span className="text-emerald-700 font-black">{collectionPercentage}%</span>
          </div>
        </div>

        {/* Remaining Dues */}
        <div
          onClick={() => onNavigateTab('collections')}
          className="surface-3d surface-3d-hover p-4 sm:p-5 rounded-3xl cursor-pointer group flex flex-col justify-between"
        >
          <div>
            <div className="flex items-center justify-between mb-2.5">
              <span className="text-xs font-bold text-slate-500">المتبقي للتحصيل</span>
              <div className="w-10 h-10 sm:w-11 sm:h-11 rounded-2xl icon-3d-gold flex items-center justify-center group-hover:scale-110 transition-transform duration-300">
                <Clock className="w-5 h-5" />
              </div>
            </div>
            <div className="text-xl sm:text-3xl font-black text-amber-700 tracking-tight tabular-nums">
              {data?.collections.remaining || '0.00'}
              <span className="text-xs font-semibold text-slate-400 mr-1.5">ج.م</span>
            </div>
          </div>

          <div className="mt-3 pt-2.5 border-t border-slate-200/70 flex items-center justify-between text-[11px] font-bold text-amber-800 group-hover:text-amber-950">
            <span>مستحقات معلقة</span>
            <ArrowRight className="w-3.5 h-3.5 rotate-180 group-hover:-translate-x-1 transition-transform" />
          </div>
        </div>

        {/* Financial Net Balance */}
        <div
          onClick={() => onNavigateTab('financials')}
          className="col-span-2 lg:col-span-4 surface-3d surface-3d-hover p-4 sm:p-5 rounded-3xl cursor-pointer group flex flex-col sm:flex-row sm:items-center justify-between gap-3"
        >
          <div className="flex items-center gap-3.5">
            <div className="w-12 h-12 rounded-2xl icon-3d-slate flex items-center justify-center group-hover:scale-110 transition-transform duration-300 shrink-0">
              <ShieldCheck className="w-6 h-6 text-emerald-400" />
            </div>
            <div>
              <span className="text-xs font-bold text-slate-500 block">صافي رصيد الصندوق</span>
              <div className="text-2xl sm:text-3xl font-black text-slate-900 tracking-tight tabular-nums">
                {data?.financials.net_balance || '0.00'}
                <span className="text-xs font-semibold text-slate-400 mr-1.5">ج.م</span>
              </div>
            </div>
          </div>

          <div className="pt-2.5 sm:pt-0 border-t sm:border-t-0 border-slate-200/70 flex items-center justify-between sm:justify-end gap-3 text-xs">
            <span className="text-teal-800 font-black bg-teal-50 px-3.5 py-2 rounded-2xl border border-teal-200/80 shadow-xs tabular-nums">
              الزيادات: +{data?.financials.overpayments}
            </span>
            <span className="text-rose-800 font-black bg-rose-50 px-3.5 py-2 rounded-2xl border border-rose-200/80 shadow-xs tabular-nums">
              المصاريف: -{data?.financials.expenses}
            </span>
            <ArrowRight className="w-4 h-4 text-slate-400 rotate-180 hidden sm:inline group-hover:-translate-x-1 group-hover:text-emerald-700 transition-all" />
          </div>
        </div>
      </div>

      {/* Two-Column 3D Strategic Overview */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {/* Payment Status Breakdown Card */}
        <div className="surface-3d p-5 sm:p-6 rounded-3xl space-y-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2.5">
              <div className="w-9 h-9 rounded-2xl icon-3d-emerald flex items-center justify-center">
                <CheckCircle2 className="w-4 h-4" />
              </div>
              <h3 className="font-black text-slate-900 text-sm sm:text-base">
                موقف ممارسات الشهر ({monthNames[month]} {year})
              </h3>
            </div>
            <button
              onClick={() => onNavigateTab('collections')}
              className="text-xs text-emerald-700 hover:text-emerald-900 font-bold flex items-center gap-1 cursor-pointer"
            >
              <span>فتح التحصيل</span>
              <ArrowRight className="w-3 h-3 rotate-180" />
            </button>
          </div>

          <div className="grid grid-cols-2 gap-3.5 text-center">
            <div className="surface-3d-recessed p-4 rounded-2xl border-emerald-200/70">
              <span className="text-xs text-emerald-800 font-bold block">تم التحصيل والسداد</span>
              <span className="text-3xl font-black text-emerald-900 mt-1 block tabular-nums">
                {data?.payment_status.fully_paid || 0}
              </span>
              <span className="text-[11px] text-emerald-700 font-semibold mt-1 block">ممارسة مسددة</span>
            </div>

            <div className="surface-3d-recessed p-4 rounded-2xl border-amber-200/70">
              <span className="text-xs text-amber-800 font-bold block">غير مسدد (في الانتظار)</span>
              <span className="text-3xl font-black text-amber-800 mt-1 block tabular-nums">
                {data?.payment_status.unpaid || 0}
              </span>
              <span className="text-[11px] text-amber-700 font-semibold mt-1 block">ممارسة معلقة</span>
            </div>
          </div>
        </div>

        {/* Receipts Distribution Card */}
        <div className="surface-3d p-5 sm:p-6 rounded-3xl space-y-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2.5">
              <div className="w-9 h-9 rounded-2xl icon-3d-teal flex items-center justify-center">
                <ReceiptText className="w-4 h-4" />
              </div>
              <h3 className="font-black text-slate-900 text-sm sm:text-base">
                موقف توثيق وتسليم الإيصالات
              </h3>
            </div>
            <button
              onClick={() => onNavigateTab('receipts')}
              className="text-xs text-emerald-700 hover:text-emerald-900 font-bold flex items-center gap-1 cursor-pointer"
            >
              <span>مركز الإيصالات</span>
              <ArrowRight className="w-3 h-3 rotate-180" />
            </button>
          </div>

          <div className="grid grid-cols-3 gap-2.5 sm:gap-3 text-center">
            <div className="surface-3d-recessed p-3.5 rounded-2xl">
              <span className="text-[11px] sm:text-xs text-emerald-800 font-bold block">تم التسليم للعضو</span>
              <span className="text-2xl font-black text-emerald-900 mt-1 block tabular-nums">
                {data?.receipts.delivered || 0}
              </span>
              <span className="text-[10px] text-emerald-700 font-semibold mt-1 block">موثق ومسلّم</span>
            </div>

            <div className="surface-3d-recessed p-3.5 rounded-2xl">
              <span className="text-[11px] sm:text-xs text-teal-800 font-bold block">مستلم من الكهرباء</span>
              <span className="text-2xl font-black text-teal-900 mt-1 block tabular-nums">
                {data?.receipts.received || 0}
              </span>
              <span className="text-[10px] text-teal-700 font-semibold mt-1 block">جاهز للتسليم</span>
            </div>

            <div className="surface-3d-recessed p-3.5 rounded-2xl">
              <span className="text-[11px] sm:text-xs text-slate-600 font-bold block">لم تستلم بعد</span>
              <span className="text-2xl font-black text-slate-800 mt-1 block tabular-nums">
                {data?.receipts.not_received || 0}
              </span>
              <span className="text-[10px] text-slate-500 font-semibold mt-1 block">لدى شركة الكهرباء</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
