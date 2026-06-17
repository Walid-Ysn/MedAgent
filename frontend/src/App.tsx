import React, { useState } from 'react';
import PatientCaseScreen from './pages/PatientCaseScreen';
import QuestionsScreen from './pages/QuestionsScreen';
import PhysicianReviewScreen from './pages/PhysicianReviewScreen';
import FinalReportScreen from './pages/FinalReportScreen';
import './App.css';
import { BackgroundGradientAnimation } from './components/ui/background-gradient-animation';
import Logo from './components/Logo';

export default function App() {
  const [screen, setScreen] = useState('case');
  const [threadId, setThreadId] = useState(null);
  const [consultationData, setConsultationData] = useState({});

  const goTo = (nextScreen, data = {}) => {
    setConsultationData(prev => ({ ...prev, ...data }));
    setScreen(nextScreen);
  };

  return (
    <BackgroundGradientAnimation containerClassName="min-h-screen w-full">
      <div className="app relative z-10">
        <header className="app-header">
          <div className="header-inner">
            <Logo />
            <span className="subtitle">Système d'orientation clinique préliminaire — Projet académique</span>
          </div>
          <div className="steps">
            {['case', 'questions', 'physician', 'report'].map((s, i) => (
              <div key={s} className={`step ${screen === s ? 'active' : ''} ${isCompleted(screen, s) ? 'done' : ''}`}>
                <span className="step-num">{i + 1}</span>
                <span className="step-label">{['Cas patient', 'Questions', 'Médecin', 'Rapport'][i]}</span>
              </div>
            ))}
          </div>
        </header>

        <main className="app-main">
          {screen === 'case' && (
            <PatientCaseScreen onNext={(tid, data) => { setThreadId(tid); goTo('questions', data); }} />
          )}
          {screen === 'questions' && (
            <QuestionsScreen
              threadId={threadId}
              initialData={consultationData}
              onNext={(data) => goTo('physician', data)}
            />
          )}
          {screen === 'physician' && (
            <PhysicianReviewScreen
              threadId={threadId}
              consultationData={consultationData}
              onNext={(data) => goTo('report', data)}
            />
          )}
          {screen === 'report' && (
            <FinalReportScreen
              threadId={threadId}
              consultationData={consultationData}
              onRestart={() => { setScreen('case'); setThreadId(null); setConsultationData({}); }}
            />
          )}
        </main>

        <footer className="app-footer">
          ⚠️ Ce système ne remplace pas une consultation médicale. Projet académique uniquement.
        </footer>
      </div>
    </BackgroundGradientAnimation>
  );
}

function isCompleted(current, screen) {
  const order = ['case', 'questions', 'physician', 'report'];
  return order.indexOf(current) > order.indexOf(screen);
}
