import React, { useState } from 'react';
import {
  Home, Users, MapPin, DollarSign, ReceiptText,
  ShieldCheck, FileSpreadsheet, LogOut, Calendar, Sparkles, Settings,
  Building2, Compass, MoreHorizontal, X, Truck
} from 'lucide-react';
import { User } from '../types';

interface NavbarProps {
  user: User | null;
  activeTab: string;
  setActiveTab: (tab: string) => void;
  onLogout: () => void;
  year: number;
  month: number;
  setYear: (y: number) => void;
  setMonth: (m: number) => void;
}

const MONTHS = [
  { value: 1, label: 'يناير' },
  { value: 2, label: 'فبراير' },
  { value: 3, label: 'مارس' },
  { value: 4, label: 'أبريل' },
  { value: 5, label: 'مايو' },
  { value: 6, label: 'يونيو' },
  { value: 7, label: 'يوليو' },
  { value: 8, label: 'أغسطس' },
  { value: 9, label: 'سبتمبر' },
  { value: 10, label: 'أكتوبر' },
  { value: 11, label: 'نوفمبر' },
  { value: 12, label: 'ديسمبر' },
];

export const Navbar: React.FC<NavbarProps> = ({
  user,
  activeTab,
  setActiveTab,
  onLogout,
  year,
  month,
  setYear,
  setMonth,
}) => {
  const navItems = [
    { id: 'dashboard', label: 'الرئيسية', icon: Home },
    { id: 'members', label: 'الأعضاء', icon: Users },
    { id: 'delivery', label: 'خط السير', icon: Truck },
    { id: 'map', label: 'الخريطة الحية', icon: Compass },
    { id: 'commercial', label: 'تجاري', icon: Building2 },
    { id: 'streets', label: 'الشوارع', icon: MapPin },
    { id: 'collections', label: 'التحصيل', icon: DollarSign },
    { id: 'receipts', label: 'الإيصالات', icon: ReceiptText },
    { id: 'financials', label: 'الماليات', icon: ShieldCheck },
    { id: 'reports', label: 'التقارير', icon: FileSpreadsheet },
    { id: 'settings', label: 'الإعدادات', icon: Settings },
  ];

  return (
    <header className="sticky top-0 z-40 glass-nav shadow-lg transition-all border-b border-emerald-500/20">
      <div className="max-w-7xl mx-auto px-3 sm:px-6 lg:px-8">
        <div className="flex items-center justify-between gap-2 min-h-16 sm:min-h-18 py-2">
          {/* Brand Logo & Area Identity */}
          <button
            type="button"
            onClick={() => setActiveTab('dashboard')}
            aria-label="العودة إلى الرئيسية"
            className="flex items-center gap-2 sm:gap-3 cursor-pointer group shrink-0 border-0 bg-transparent p-0 text-right"
          >
            <div className="relative">
              <div className="w-9 h-9 sm:w-11 sm:h-11 rounded-2xl bg-gradient-to-tr from-emerald-500 via-teal-400 to-emerald-300 flex items-center justify-center shadow-lg shadow-emerald-950/60 border border-emerald-300/40 group-hover:scale-105 transition-transform duration-300">
                <span className="text-xl sm:text-2xl drop-shadow">🌱</span>
              </div>
              <div className="absolute -bottom-1 -right-1 w-4 h-4 rounded-full bg-emerald-400 border-2 border-emerald-950 flex items-center justify-center">
                <Sparkles className="w-2.5 h-2.5 text-emerald-950" />
              </div>
            </div>

            <div>
              <div className="flex items-center gap-1.5">
                <span className="font-black text-base sm:text-xl text-white tracking-tight drop-shadow-sm whitespace-nowrap">
                  الثورة الخضراء
                </span>
                <span className="hidden sm:inline-block px-2 py-0.5 rounded-full text-[10px] font-bold bg-emerald-500/20 text-emerald-300 border border-emerald-400/30">
                  الإدارة الميدانية
                </span>
              </div>
              <div className="hidden sm:block text-[11px] text-emerald-200/90 font-medium">
                نظام إدارة الشوارع والتحصيل والممارسات
              </div>
            </div>
          </button>

          {/* Desktop & Tablet Navigation Links */}
          <nav aria-label="التنقل الرئيسي" className="hidden lg:flex items-center gap-1 bg-emerald-950/60 p-1.5 rounded-2xl border border-emerald-800/70 shadow-inner overflow-x-auto max-w-[55vw] xl:max-w-none">
            {navItems.map((tab) => {
              const Icon = tab.icon;
              const isActive = activeTab === tab.id;
              const isDelivery = tab.id === 'delivery';

              let activeClass = 'bg-gradient-to-r from-emerald-600 to-teal-600 text-white shadow-md shadow-emerald-950/50 scale-[1.02]';
              if (isDelivery) {
                activeClass = 'bg-gradient-to-r from-blue-600 to-indigo-600 text-white shadow-md shadow-indigo-950/60 ring-1 ring-blue-300/40 scale-[1.03]';
              }

              let inactiveClass = 'text-emerald-200 hover:text-white hover:bg-emerald-900/40';
              if (isDelivery) {
                inactiveClass = 'text-blue-200 hover:text-white hover:bg-blue-900/40 border border-blue-400/20';
              }

              return (
                <button
                  key={tab.id}
                  type="button"
                  onClick={() => setActiveTab(tab.id)}
                  aria-current={isActive ? 'page' : undefined}
                  className={`flex items-center gap-1.5 px-2.5 xl:px-3 py-1.5 rounded-xl text-xs font-bold transition-all duration-200 cursor-pointer whitespace-nowrap ${
                    isActive ? activeClass : inactiveClass
                  }`}
                >
                  <Icon className={`w-3.5 h-3.5 ${isActive ? 'stroke-[2.5]' : ''} ${isDelivery && !isActive ? 'text-blue-300' : ''}`} />
                  <span>{tab.label}</span>
                </button>
              );
            })}
          </nav>

          {/* Period Selector & Quick Actions */}
          <div className="flex items-center gap-1.5 sm:gap-2 shrink-0">
            {/* Global Year / Month Selector Pill */}
            <div className="flex items-center bg-emerald-950/80 hover:bg-emerald-950 rounded-2xl px-2 sm:px-3 py-1.5 border border-emerald-700/60 shadow-inner transition-colors">
              <Calendar className="w-3.5 h-3.5 text-emerald-400 ml-1.5 hidden sm:inline" />
              <select
                aria-label="الشهر المحدد"
                value={month}
                onChange={(e) => setMonth(Number(e.target.value))}
                className="bg-transparent text-xs sm:text-sm font-bold text-white outline-none cursor-pointer text-center"
              >
                {MONTHS.map((m) => (
                  <option key={m.value} value={m.value} className="bg-slate-900 text-white font-semibold">
                    {m.label}
                  </option>
                ))}
              </select>
              <span className="text-emerald-500 font-bold px-1">/</span>
              <select
                aria-label="السنة المحددة"
                value={year}
                onChange={(e) => setYear(Number(e.target.value))}
                className="bg-transparent text-xs sm:text-sm font-bold text-white outline-none cursor-pointer text-center"
              >
                {[2024, 2025, 2026, 2027, 2028, 2029, 2030].map((y) => (
                  <option key={y} value={y} className="bg-slate-900 text-white font-semibold">
                    {y}
                  </option>
                ))}
              </select>
            </div>

            {/* Logout Button */}
            {user && (
              <button
                onClick={onLogout}
                aria-label="تسجيل الخروج"
                title="تسجيل الخروج"
                className="w-8 h-8 sm:w-10 sm:h-10 shrink-0 rounded-2xl bg-emerald-950/80 hover:bg-rose-600/90 text-emerald-300 hover:text-white flex items-center justify-center border border-emerald-700/60 hover:border-rose-500 transition-all duration-200 shadow-inner active:scale-95 cursor-pointer"
              >
                <LogOut className="w-4 h-4" />
              </button>
            )}
          </div>
        </div>
      </div>
    </header>
  );
};

export const BottomNav: React.FC<{
  activeTab: string;
  setActiveTab: (tab: string) => void;
}> = ({ activeTab, setActiveTab }) => {
  const [showMoreMenu, setShowMoreMenu] = useState(false);

  // 4 Primary Mobile Tabs
  const primaryTabs = [
    { id: 'dashboard', label: 'الرئيسية', icon: Home },
    { id: 'members', label: 'الأعضاء', icon: Users },
    { id: 'map', label: 'الخريطة', icon: Compass },
    { id: 'collections', label: 'التحصيل', icon: DollarSign },
  ];

  // Secondary Tabs in "المزيد" Drawer
  const secondaryTabs = [
    { id: 'delivery', label: 'خط السير والتسليم', desc: 'توزيع الإيصالات وترتيب وتوجيه خط السير', icon: Truck },
    { id: 'commercial', label: 'النشاط التجاري المستقل', desc: 'إدارة الجهات التجارية والشركات', icon: Building2 },
    { id: 'streets', label: 'توزيع الشوارع (1 - 20)', desc: 'استعراض الشوارع والعقارات التابعة', icon: MapPin },
    { id: 'receipts', label: 'إدارة الإيصالات والتسليم', desc: 'متابعة أرقام الإيصالات وصور السندات', icon: ReceiptText },
    { id: 'financials', label: 'المركز المالي والمصروفات', desc: 'المقبوضات والمصروفات وصافي الصندوق', icon: ShieldCheck },
    { id: 'reports', label: 'التقارير وطباعة البيانات', desc: 'تصدير إكسيل وكشوفات المتابعة', icon: FileSpreadsheet },
    { id: 'settings', label: 'إعدادات النظام والأمان', desc: 'النسخ الاحتياطي وتغيير كلمة المرور', icon: Settings },
  ];

  const isMoreActive = secondaryTabs.some((t) => t.id === activeTab);

  return (
    <>
      {/* Mobile Bottom Navigation Bar */}
      <nav aria-label="التنقل السريع" className="lg:hidden fixed bottom-0 left-0 right-0 z-50 glass-bottom-nav shadow-2xl pb-safe">
        <div className="flex items-center justify-around h-16 max-w-md mx-auto px-2">
          {primaryTabs.map((tab) => {
            const Icon = tab.icon;
            const isActive = activeTab === tab.id;
            return (
              <button
                key={tab.id}
                type="button"
                onClick={() => {
                  setShowMoreMenu(false);
                  setActiveTab(tab.id);
                }}
                aria-current={isActive ? 'page' : undefined}
                className={`flex-1 flex flex-col items-center justify-center gap-0.5 transition-all relative py-1 cursor-pointer ${
                  isActive ? 'text-emerald-900 font-black' : 'text-slate-500 hover:text-slate-800 font-semibold'
                }`}
              >
                <div
                  className={`p-1.5 rounded-xl transition-all duration-200 ${
                    isActive
                      ? 'bg-gradient-to-tr from-emerald-700 to-teal-600 text-white shadow-md shadow-emerald-700/30 scale-105 -translate-y-0.5'
                      : 'text-slate-500'
                  }`}
                >
                  <Icon className="w-4 h-4 stroke-[2.5]" />
                </div>
                <span className={`text-[10px] tracking-tight leading-none truncate max-w-full ${isActive ? 'font-bold text-emerald-950' : ''}`}>
                  {tab.label}
                </span>
              </button>
            );
          })}

          {/* "More" Tab Button */}
          <button
            type="button"
            aria-expanded={showMoreMenu}
            aria-controls="mobile-secondary-navigation"
            aria-current={isMoreActive ? 'page' : undefined}
            onClick={() => setShowMoreMenu(!showMoreMenu)}
            className={`flex-1 flex flex-col items-center justify-center gap-0.5 transition-all relative py-1 cursor-pointer ${
              isMoreActive || showMoreMenu ? 'text-emerald-900 font-black' : 'text-slate-500 hover:text-slate-800 font-semibold'
            }`}
          >
            <div
              className={`p-1.5 rounded-xl transition-all duration-200 ${
                isMoreActive || showMoreMenu
                  ? 'bg-gradient-to-tr from-emerald-700 to-teal-600 text-white shadow-md shadow-emerald-700/30 scale-105 -translate-y-0.5'
                  : 'text-slate-500'
              }`}
            >
              <MoreHorizontal className="w-4 h-4 stroke-[2.5]" />
            </div>
            <span className={`text-[10px] tracking-tight leading-none truncate max-w-full ${isMoreActive || showMoreMenu ? 'font-bold text-emerald-950' : ''}`}>
              المزيد
            </span>
          </button>
        </div>
      </nav>

      {/* "More" Sheet Modal for Mobile */}
      {showMoreMenu && (
        <div className="lg:hidden fixed inset-0 z-50 flex flex-col justify-end bg-black/60 backdrop-blur-xs animate-fade-in" onClick={() => setShowMoreMenu(false)}>
          <div
            id="mobile-secondary-navigation"
            role="dialog"
            aria-modal="true"
            aria-labelledby="mobile-secondary-navigation-title"
            className="w-full bg-white rounded-t-3xl p-5 shadow-2xl border-t border-slate-200 max-h-[80vh] overflow-y-auto animate-slide-up"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-between border-b border-slate-100 pb-3 mb-4">
              <div className="flex items-center gap-2">
                <div className="w-7 h-7 rounded-lg bg-emerald-100 text-emerald-800 flex items-center justify-center">
                  <Sparkles className="w-3.5 h-3.5" />
                </div>
                <h3 id="mobile-secondary-navigation-title" className="font-black text-slate-900 text-sm">أقسام وخدمات المنظومة</h3>
              </div>
              <button
                type="button"
                aria-label="إغلاق قائمة الأقسام"
                onClick={() => setShowMoreMenu(false)}
                className="w-8 h-8 rounded-full bg-slate-100 hover:bg-slate-200 text-slate-600 flex items-center justify-center cursor-pointer"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
              {secondaryTabs.map((item) => {
                const Icon = item.icon;
                const isActive = activeTab === item.id;
                const isDelivery = item.id === 'delivery';
                return (
                  <button
                    key={item.id}
                    type="button"
                    aria-current={isActive ? 'page' : undefined}
                    onClick={() => {
                      setActiveTab(item.id);
                      setShowMoreMenu(false);
                    }}
                    className={`flex items-center gap-3 p-3.5 rounded-2xl border text-right transition-all cursor-pointer ${
                      isActive
                        ? isDelivery
                          ? 'bg-indigo-50 border-indigo-400 text-indigo-950 shadow-md ring-1 ring-indigo-400/40'
                          : 'bg-emerald-50 border-emerald-300 text-emerald-900 shadow-sm'
                        : isDelivery
                          ? 'bg-blue-50/50 border-blue-200/80 hover:bg-blue-50 text-slate-800'
                          : 'bg-slate-50 border-slate-200/80 hover:bg-slate-100 text-slate-700'
                    }`}
                  >
                    <div
                      className={`w-10 h-10 rounded-xl flex items-center justify-center shrink-0 ${
                        isActive
                          ? isDelivery
                            ? 'bg-gradient-to-tr from-blue-600 to-indigo-600 text-white shadow-md'
                            : 'bg-emerald-600 text-white'
                          : isDelivery
                            ? 'bg-indigo-100 text-indigo-700 shadow-xs'
                            : 'bg-white text-slate-700 shadow-xs'
                      }`}
                    >
                      <Icon className="w-5 h-5" />
                    </div>
                    <div>
                      <div className="font-black text-xs text-slate-900">{item.label}</div>
                      <div className="text-[10px] text-slate-500 mt-0.5">{item.desc}</div>
                    </div>
                  </button>
                );
              })}
            </div>
          </div>
        </div>
      )}
    </>
  );
};
