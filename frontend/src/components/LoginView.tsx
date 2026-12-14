import React, { useState, useEffect } from 'react';
import { Lock, User, Check, Sparkles, ShieldCheck, Eye, EyeOff, KeyRound, Building2 } from 'lucide-react';
import { authApi } from '../api/client';
import { User as UserType } from '../types';

interface LoginViewProps {
  onLoginSuccess: (user: UserType) => void;
}

export const LoginView: React.FC<LoginViewProps> = ({ onLoginSuccess }) => {
  const [username, setUsername] = useState(() => localStorage.getItem('green_rev_saved_user') || 'engineer');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [rememberMe, setRememberMe] = useState(true);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const quickRoles = [
    { label: 'المهندس المسؤول', username: 'engineer', icon: '👷' },
    { label: 'الإدارة العامة', username: 'admin', icon: '👑' },
  ];

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!username.trim()) {
      setError('يرجى إدخال اسم المستخدم');
      return;
    }
    if (password === '') {
      setError('يرجى إدخال كلمة المرور');
      return;
    }

    if (rememberMe) {
      localStorage.setItem('green_rev_saved_user', username.trim());
    } else {
      localStorage.removeItem('green_rev_saved_user');
    }

    setLoading(true);
    setError('');
    try {
      const res = await authApi.login(username.trim(), password);
      if (res.success) {
        onLoginSuccess(res.user);
      } else {
        setError(res.error || 'فشل تسجيل الدخول');
      }
    } catch (err: any) {
      setError(err.response?.data?.error || 'اسم المستخدم أو كلمة المرور غير صحيحة');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#021713] flex flex-col justify-center items-center p-4 sm:p-6 text-white relative overflow-hidden selection:bg-emerald-400 selection:text-slate-950">
      {/* Spatial 3D Architectural Grid & Ambient Aurora */}
      <div className="absolute inset-0 bg-spatial-grid opacity-60 pointer-events-none" />
      <div className="absolute -top-24 right-1/4 w-[28rem] h-[28rem] bg-emerald-500/20 rounded-full blur-[140px] pointer-events-none animate-pulse-glow" />
      <div className="absolute -bottom-32 -left-20 w-[26rem] h-[26rem] bg-amber-500/12 rounded-full blur-[140px] pointer-events-none" />
      <div className="absolute top-1/2 left-1/3 w-72 h-72 bg-teal-400/10 rounded-full blur-[120px] pointer-events-none" />

      <div className="max-w-md w-full hero-3d-obsidian rounded-[2rem] p-6 sm:p-9 relative z-10 animate-slide-up">
        {/* Brand Header with 3D Floating Emblem */}
        <div className="text-center space-y-3 mb-7">
          <div className="relative inline-block animate-float-3d">
            <div className="w-20 h-20 rounded-3xl icon-3d-emerald mx-auto flex items-center justify-center text-4xl">
              <span className="drop-shadow-lg">🌱</span>
            </div>
            <div className="absolute -bottom-1.5 -right-1.5 w-8 h-8 rounded-2xl icon-3d-gold flex items-center justify-center shadow-lg">
              <Sparkles className="w-4 h-4 text-slate-950 stroke-[2.5]" />
            </div>
          </div>

          <h1 className="text-2xl sm:text-3xl font-black tracking-tight text-white mt-4 drop-shadow">
            منظومة الثورة الخضراء
          </h1>
          <p className="text-xs text-emerald-300/90 font-bold tracking-wide">
            نظام الإدارة الميدانية والتحصيل الذكي (الشوارع 1 - 20)
          </p>
        </div>

        {/* Quick Account Switcher 3D Chips */}
        <div className="mb-5">
          <div className="text-[11px] font-bold text-slate-300/80 mb-2 text-right">اختيار الحساب السريع:</div>
          <div className="grid grid-cols-2 gap-2.5 p-1.5 rounded-2xl bg-black/30 border border-white/10 shadow-inner">
            {quickRoles.map((role) => (
              <button
                key={role.username}
                type="button"
                onClick={() => {
                  setUsername(role.username);
                  setError('');
                }}
                className={`flex items-center justify-center gap-2 py-2.5 px-3 rounded-xl text-xs font-black transition-all cursor-pointer active:scale-95 ${
                  username === role.username
                    ? 'bg-gradient-to-b from-emerald-500/35 to-emerald-600/20 border border-emerald-400/60 text-emerald-200 shadow-lg shadow-emerald-950/60'
                    : 'text-slate-400 hover:text-slate-100 hover:bg-white/5 border border-transparent'
                }`}
              >
                <span>{role.icon}</span>
                <span>{role.label}</span>
              </button>
            ))}
          </div>
        </div>

        {error && (
          <div className="mb-5 p-3.5 bg-rose-500/15 border border-rose-500/40 text-rose-300 rounded-2xl text-xs font-bold text-right animate-slide-up flex items-center gap-2">
            <span className="text-rose-400">⚠️</span>
            <span>{error}</span>
          </div>
        )}

        {/* Login Form */}
        <form onSubmit={handleSubmit} className="space-y-4 text-right">
          <div>
            <label className="block text-xs font-bold text-slate-300 mb-1.5">اسم المستخدم</label>
            <div className="relative">
              <User className="w-4 h-4 text-emerald-400 absolute right-4 top-4" />
              <input
                type="text"
                required
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                placeholder="engineer"
                autoComplete="username"
                className="w-full pr-11 pl-4 py-3.5 bg-slate-800/90 border border-slate-700/80 rounded-2xl text-white placeholder-slate-500 focus:outline-none focus:border-emerald-500 focus:ring-4 focus:ring-emerald-500/20 text-sm font-bold transition-all text-right"
              />
            </div>
          </div>

          <div>
            <div className="flex items-center justify-between mb-1.5">
              <span className="text-[11px] font-semibold text-emerald-400/90">
                حرية تامة (أرقام فقط أو حروف أو رموز بدون قيود)
              </span>
              <label className="text-xs font-bold text-slate-300">كلمة المرور</label>
            </div>
            <div className="relative">
              <button
                type="button"
                onClick={() => setShowPassword(!showPassword)}
                className="absolute left-3.5 top-3.5 text-slate-400 hover:text-emerald-400 transition-colors p-1"
                title={showPassword ? 'إخفاء كلمة المرور' : 'إظهار كلمة المرور'}
              >
                {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
              </button>
              <Lock className="w-4 h-4 text-emerald-400 absolute right-4 top-4" />
              <input
                type={showPassword ? 'text' : 'password'}
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="أدخل كلمة المرور..."
                autoComplete="current-password"
                className="w-full pr-11 pl-11 py-3.5 bg-slate-800/90 border border-slate-700/80 rounded-2xl text-white placeholder-slate-500 focus:outline-none focus:border-emerald-500 focus:ring-4 focus:ring-emerald-500/20 text-sm font-bold transition-all text-right font-mono"
              />
            </div>
          </div>

          {/* Remember me toggle */}
          <div className="flex items-center justify-between pt-1">
            <span className="text-[11px] text-slate-400 font-medium">
              حفظ اسم المستخدم على هذا الجهاز
            </span>
            <label className="flex items-center gap-2 cursor-pointer select-none">
              <input
                type="checkbox"
                checked={rememberMe}
                onChange={(e) => setRememberMe(e.target.checked)}
                className="w-4 h-4 rounded bg-slate-800 border-slate-700 text-emerald-600 focus:ring-emerald-500 focus:ring-offset-slate-900 cursor-pointer accent-emerald-500"
              />
              <span className="text-xs font-bold text-slate-300">تذكرني</span>
            </label>
          </div>

          <button
            type="submit"
            disabled={loading}
            className="w-full mt-2 py-4 rounded-2xl btn-3d-primary text-white font-black text-sm flex items-center justify-center gap-2 cursor-pointer disabled:opacity-50"
          >
            <Check className="w-4 h-4 stroke-[3]" />
            <span>{loading ? 'جاري التحقق والدخول...' : 'تسجيل الدخول للمنظومة'}</span>
          </button>
        </form>

        <div className="mt-7 pt-4 border-t border-slate-800/80 text-center text-slate-400 text-[11px] font-medium flex items-center justify-center gap-1.5">
          <ShieldCheck className="w-3.5 h-3.5 text-emerald-400 shrink-0" />
          <span>منظومة مؤمنة ومشفرة — بيانات حقيقية للعميل بدون فقدان (Zero Data Loss)</span>
        </div>
      </div>
    </div>
  );
};
