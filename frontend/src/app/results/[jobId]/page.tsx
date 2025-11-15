'use client';

import { useEffect, useState } from 'react';
import { useRouter, useParams } from 'next/navigation';
import { useAuth } from '@/context/AuthContext';
import analysisService, { Analysis } from '@/services/analysis.service';
import { 
  FileText, 
  TrendingUp, 
  Download, 
  CheckCircle, 
  AlertCircle,
  ArrowLeft,
  Loader,
  Star,
  ThumbsUp,
  AlertTriangle
} from 'lucide-react';
import {
  RadarChart,
  PolarGrid,
  PolarAngleAxis,
  PolarRadiusAxis,
  Radar,
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  Cell
} from 'recharts';

export default function ResultsPage() {
  const { isAuthenticated } = useAuth();
  const router = useRouter();
  const params = useParams();
  const jobId = params?.jobId as string;

  const [analysis, setAnalysis] = useState<Analysis | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [polling, setPolling] = useState(true);

  useEffect(() => {
    if (!isAuthenticated) {
      router.push('/login');
      return;
    }

    if (jobId) {
      loadAnalysis();
    }
  }, [isAuthenticated, jobId]);

  const loadAnalysis = async () => {
    try {
      // Intentar obtener el análisis
      const result = await analysisService.getAnalysis(jobId);
      
      if (result.status === 'completed') {
        setAnalysis(result);
        setPolling(false);
      } else if (result.status === 'failed') {
        setError(result.error_message || 'El análisis falló');
        setPolling(false);
      } else {
        // Si está en proceso, seguir haciendo polling
        setTimeout(loadAnalysis, 3000);
      }
    } catch (err: any) {
      setError(err.response?.data?.error || 'Error al cargar los resultados');
      setPolling(false);
    } finally {
      setLoading(false);
    }
  };

  const getScoreColor = (score: number) => {
    if (score >= 90) return 'text-green-600';
    if (score >= 75) return 'text-blue-600';
    if (score >= 60) return 'text-yellow-600';
    return 'text-red-600';
  };

  const getScoreLabel = (score: number) => {
    if (score >= 90) return 'Excelente';
    if (score >= 75) return 'Muy Bueno';
    if (score >= 60) return 'Bueno';
    if (score >= 50) return 'Aceptable';
    return 'Insuficiente';
  };

  const getScoreIcon = (score: number) => {
    if (score >= 75) return <ThumbsUp className="w-8 h-8" />;
    if (score >= 60) return <CheckCircle className="w-8 h-8" />;
    return <AlertTriangle className="w-8 h-8" />;
  };

  if (loading || polling) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-center">
          <Loader className="w-12 h-12 animate-spin text-blue-600 mx-auto mb-4" />
          <h2 className="text-xl font-semibold text-gray-900 mb-2">
            {polling ? 'Analizando documento...' : 'Cargando resultados...'}
          </h2>
          <p className="text-gray-600">
            {polling ? 'Esto puede tomar 2-3 minutos' : 'Por favor espera'}
          </p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center p-4">
        <div className="max-w-md w-full bg-white rounded-2xl shadow-xl p-8 text-center">
          <AlertCircle className="w-16 h-16 text-red-600 mx-auto mb-4" />
          <h2 className="text-2xl font-bold text-gray-900 mb-2">Error</h2>
          <p className="text-gray-600 mb-6">{error}</p>
          <button
            onClick={() => router.push('/dashboard')}
            className="bg-blue-600 text-white px-6 py-3 rounded-lg font-semibold hover:bg-blue-700 transition"
          >
            Volver al Dashboard
          </button>
        </div>
      </div>
    );
  }

  if (!analysis) {
    return null;
  }

  const scores = analysis.scores || { completeness: 0, relevance: 0, depth: 0, global: 0 };
  const globalScore = scores.global || 0;

  // Datos para gráfica radar
  const radarData = [
    { subject: 'Completitud', value: scores.completeness, fullMark: 100 },
    { subject: 'Pertinencia', value: scores.relevance, fullMark: 100 },
    { subject: 'Profundidad', value: scores.depth, fullMark: 100 },
  ];

  // Datos para gráfica de barras por secciones
  const sectionsData = analysis.sections_scores 
    ? Object.entries(analysis.sections_scores).map(([name, score]) => ({
        name: name.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase()),
        score: score as number
      }))
    : [];

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white border-b border-gray-200">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center">
              <button
                onClick={() => router.push('/dashboard')}
                className="text-gray-600 hover:text-gray-900 mr-4 flex items-center"
              >
                <ArrowLeft className="w-5 h-5 mr-1" />
                Volver
              </button>
              <h1 className="text-2xl font-bold text-gray-900">Resultados del Análisis</h1>
            </div>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Global Score Card */}
        <div className="bg-gradient-to-br from-blue-600 to-indigo-700 rounded-2xl shadow-xl p-8 mb-8 text-white">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-2xl font-bold mb-2">Puntaje Global</h2>
              <div className="flex items-center space-x-4">
                <span className="text-7xl font-bold">{globalScore}</span>
                <div>
                  <span className="text-3xl font-semibold">/100</span>
                  <div className="flex items-center mt-2">
                    {[...Array(5)].map((_, i) => (
                      <Star
                        key={i}
                        className={`w-5 h-5 ${
                          i < Math.floor(globalScore / 20) ? 'fill-yellow-400 text-yellow-400' : 'text-white/30'
                        }`}
                      />
                    ))}
                  </div>
                </div>
              </div>
              <p className="text-xl font-semibold mt-4 text-blue-100">
                {getScoreLabel(globalScore)}
              </p>
            </div>
            <div className="text-white/80">
              {getScoreIcon(globalScore)}
            </div>
          </div>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-8 mb-8">
          {/* Score Breakdown */}
          <div className="bg-white rounded-xl shadow-lg p-6">
            <h3 className="text-lg font-bold text-gray-900 mb-6">Desglose por Nivel</h3>
            
            <div className="space-y-4">
              {/* Completeness */}
              <div>
                <div className="flex items-center justify-between mb-2">
                  <span className="text-sm font-semibold text-gray-700">
                    Completitud Estructural (25%)
                  </span>
                  <span className={`text-lg font-bold ${getScoreColor(scores.completeness)}`}>
                    {scores.completeness}/100
                  </span>
                </div>
                <div className="h-3 bg-gray-200 rounded-full overflow-hidden">
                  <div 
                    className="h-full bg-blue-600 transition-all duration-500"
                    style={{ width: `${scores.completeness}%` }}
                  />
                </div>
              </div>

              {/* Relevance */}
              <div>
                <div className="flex items-center justify-between mb-2">
                  <span className="text-sm font-semibold text-gray-700">
                    Pertinencia Pedagógica (45%)
                  </span>
                  <span className={`text-lg font-bold ${getScoreColor(scores.relevance)}`}>
                    {scores.relevance}/100
                  </span>
                </div>
                <div className="h-3 bg-gray-200 rounded-full overflow-hidden">
                  <div 
                    className="h-full bg-purple-600 transition-all duration-500"
                    style={{ width: `${scores.relevance}%` }}
                  />
                </div>
              </div>

              {/* Depth */}
              <div>
                <div className="flex items-center justify-between mb-2">
                  <span className="text-sm font-semibold text-gray-700">
                    Profundidad de Análisis (30%)
                  </span>
                  <span className={`text-lg font-bold ${getScoreColor(scores.depth)}`}>
                    {scores.depth}/100
                  </span>
                </div>
                <div className="h-3 bg-gray-200 rounded-full overflow-hidden">
                  <div 
                    className="h-full bg-green-600 transition-all duration-500"
                    style={{ width: `${scores.depth}%` }}
                  />
                </div>
              </div>
            </div>

            {/* Processing Time */}
            {analysis.processing_time_seconds && (
              <div className="mt-6 pt-6 border-t border-gray-200">
                <p className="text-sm text-gray-600">
                  <span className="font-semibold">Tiempo de análisis:</span>{' '}
                  {Math.round(analysis.processing_time_seconds)} segundos
                </p>
              </div>
            )}
          </div>

          {/* Radar Chart */}
          <div className="bg-white rounded-xl shadow-lg p-6">
            <h3 className="text-lg font-bold text-gray-900 mb-6">Visualización Radar</h3>
            <ResponsiveContainer width="100%" height={300}>
              <RadarChart data={radarData}>
                <PolarGrid />
                <PolarAngleAxis dataKey="subject" />
                <PolarRadiusAxis angle={90} domain={[0, 100]} />
                <Radar
                  name="Puntaje"
                  dataKey="value"
                  stroke="#3b82f6"
                  fill="#3b82f6"
                  fillOpacity={0.6}
                />
              </RadarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Sections Scores */}
        {sectionsData.length > 0 && (
          <div className="bg-white rounded-xl shadow-lg p-6 mb-8">
            <h3 className="text-lg font-bold text-gray-900 mb-6">Puntajes por Sección</h3>
            <ResponsiveContainer width="100%" height={400}>
              <BarChart data={sectionsData}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="name" angle={-45} textAnchor="end" height={100} />
                <YAxis domain={[0, 100]} />
                <Tooltip />
                <Legend />
                <Bar dataKey="score" fill="#3b82f6">
                  {sectionsData.map((entry, index) => (
                    <Cell 
                      key={`cell-${index}`} 
                      fill={
                        entry.score >= 75 ? '#10b981' : 
                        entry.score >= 60 ? '#3b82f6' : 
                        entry.score >= 50 ? '#f59e0b' : '#ef4444'
                      }
                    />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        )}

        {/* Feedback */}
        {analysis.feedback_text && (
          <div className="bg-white rounded-xl shadow-lg p-6 mb-8">
            <h3 className="text-lg font-bold text-gray-900 mb-4 flex items-center">
              <FileText className="w-5 h-5 mr-2 text-blue-600" />
              Retroalimentación Detallada
            </h3>
            <div className="prose prose-sm max-w-none">
              <p className="text-gray-700 whitespace-pre-wrap">{analysis.feedback_text}</p>
            </div>
          </div>
        )}

        {/* Recommendations */}
        {analysis.recommendations && analysis.recommendations.length > 0 && (
          <div className="bg-white rounded-xl shadow-lg p-6 mb-8">
            <h3 className="text-lg font-bold text-gray-900 mb-4 flex items-center">
              <TrendingUp className="w-5 h-5 mr-2 text-green-600" />
              Recomendaciones para Mejorar
            </h3>
            <ul className="space-y-3">
              {analysis.recommendations.map((rec, index) => (
                <li key={index} className="flex items-start">
                  <CheckCircle className="w-5 h-5 text-green-600 mr-3 mt-0.5 flex-shrink-0" />
                  <span className="text-gray-700">{rec}</span>
                </li>
              ))}
            </ul>
          </div>
        )}

        {/* Download Button */}
        <div className="bg-white rounded-xl shadow-lg p-6">
          <button className="w-full md:w-auto bg-blue-600 text-white px-6 py-3 rounded-lg font-semibold hover:bg-blue-700 transition flex items-center justify-center">
            <Download className="w-5 h-5 mr-2" />
            Descargar Reporte PDF
          </button>
          <p className="text-sm text-gray-600 mt-3">
            Descarga un reporte completo con todos los detalles del análisis
          </p>
        </div>
      </main>
    </div>
  );
}
