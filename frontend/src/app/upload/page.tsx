'use client';

import { useState, useCallback } from 'react';
import { useRouter } from 'next/navigation';
import { useAuth } from '@/context/AuthContext';
import documentService from '@/services/document.service';
import { Upload, FileText, AlertCircle, CheckCircle, X, Loader } from 'lucide-react';

export default function UploadPage() {
  const { user, isAuthenticated } = useAuth();
  const router = useRouter();
  const [file, setFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState(false);
  const [jobId, setJobId] = useState('');
  const [dragActive, setDragActive] = useState(false);

  if (!isAuthenticated) {
    router.push('/login');
    return null;
  }

  const validateFile = (file: File): string | null => {
    const maxSize = 50 * 1024 * 1024; // 50MB
    const allowedTypes = ['application/pdf', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'];

    if (!allowedTypes.includes(file.type)) {
      return 'Solo se permiten archivos PDF y DOCX';
    }

    if (file.size > maxSize) {
      return 'El archivo excede el tamaño máximo de 50MB';
    }

    return null;
  };

  const handleDrag = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === 'dragenter' || e.type === 'dragover') {
      setDragActive(true);
    } else if (e.type === 'dragleave') {
      setDragActive(false);
    }
  }, []);

  const handleDrop = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);
    setError('');

    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      const droppedFile = e.dataTransfer.files[0];
      const validationError = validateFile(droppedFile);
      
      if (validationError) {
        setError(validationError);
      } else {
        setFile(droppedFile);
      }
    }
  }, []);

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    setError('');
    if (e.target.files && e.target.files[0]) {
      const selectedFile = e.target.files[0];
      const validationError = validateFile(selectedFile);
      
      if (validationError) {
        setError(validationError);
      } else {
        setFile(selectedFile);
      }
    }
  };

  const handleUpload = async () => {
    if (!file) return;

    setUploading(true);
    setError('');

    try {
      const response = await documentService.uploadDocument(file);
      setSuccess(true);
      setJobId(response.job_id);
      
      // Redirigir después de 3 segundos
      setTimeout(() => {
        router.push('/dashboard');
      }, 3000);
    } catch (err: any) {
      setError(err.response?.data?.error || 'Error al subir el documento');
    } finally {
      setUploading(false);
    }
  };

  const removeFile = () => {
    setFile(null);
    setError('');
  };

  const formatFileSize = (bytes: number): string => {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return Math.round(bytes / Math.pow(k, i) * 100) / 100 + ' ' + sizes[i];
  };

  if (success) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center p-4">
        <div className="max-w-md w-full bg-white rounded-2xl shadow-xl p-8 text-center">
          <div className="inline-flex items-center justify-center w-16 h-16 bg-green-100 rounded-full mb-4">
            <CheckCircle className="w-8 h-8 text-green-600" />
          </div>
          <h2 className="text-2xl font-bold text-gray-900 mb-2">¡Documento Subido!</h2>
          <p className="text-gray-600 mb-4">
            Tu documento está siendo analizado
          </p>
          <div className="bg-blue-50 rounded-lg p-4 mb-6">
            <p className="text-sm text-gray-700">
              <span className="font-semibold">Job ID:</span> {jobId}
            </p>
            <p className="text-xs text-gray-600 mt-2">
              Tiempo estimado: 2-3 minutos
            </p>
          </div>
          <p className="text-sm text-gray-600 mb-4">
            Serás redirigido al dashboard...
          </p>
          <button
            onClick={() => router.push('/dashboard')}
            className="text-blue-600 hover:underline text-sm"
          >
            Ir ahora →
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white border-b border-gray-200">
        <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center">
              <button
                onClick={() => router.push('/dashboard')}
                className="text-gray-600 hover:text-gray-900 mr-4"
              >
                ← Volver
              </button>
              <h1 className="text-2xl font-bold text-gray-900">Subir Documento</h1>
            </div>
            <span className="text-sm text-gray-600">{user?.username}</span>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Instructions */}
        <div className="bg-blue-50 border border-blue-200 rounded-lg p-4 mb-6">
          <h3 className="text-sm font-semibold text-blue-900 mb-2">Instrucciones:</h3>
          <ul className="text-sm text-blue-800 space-y-1">
            <li>✓ Formatos aceptados: PDF, DOCX</li>
            <li>✓ Tamaño máximo: 50 MB</li>
            <li>✓ Asegúrate que el texto sea seleccionable (no solo imagen)</li>
            <li>✓ Incluye todas las secciones requeridas</li>
          </ul>
        </div>

        {/* Error Alert */}
        {error && (
          <div className="mb-6 p-4 bg-red-50 border border-red-200 rounded-lg flex items-start">
            <AlertCircle className="w-5 h-5 text-red-600 mt-0.5 mr-3 flex-shrink-0" />
            <p className="text-sm text-red-800">{error}</p>
          </div>
        )}

        {/* Upload Area */}
        <div className="bg-white rounded-xl shadow-lg overflow-hidden">
          {!file ? (
            <div
              onDragEnter={handleDrag}
              onDragLeave={handleDrag}
              onDragOver={handleDrag}
              onDrop={handleDrop}
              className={`border-2 border-dashed rounded-lg p-12 text-center transition-colors ${
                dragActive ? 'border-blue-500 bg-blue-50' : 'border-gray-300'
              }`}
            >
              <Upload className={`w-16 h-16 mx-auto mb-4 ${
                dragActive ? 'text-blue-500' : 'text-gray-400'
              }`} />
              <h3 className="text-lg font-semibold text-gray-900 mb-2">
                Arrastra tu documento aquí
              </h3>
              <p className="text-gray-600 mb-4">
                o haz clic para seleccionar
              </p>
              <label className="inline-block">
                <span className="bg-blue-600 text-white px-6 py-3 rounded-lg font-semibold hover:bg-blue-700 transition cursor-pointer">
                  Seleccionar Archivo
                </span>
                <input
                  type="file"
                  onChange={handleFileChange}
                  accept=".pdf,.docx"
                  className="hidden"
                />
              </label>
              <p className="text-sm text-gray-500 mt-4">
                PDF o DOCX • Máx. 50MB
              </p>
            </div>
          ) : (
            <div className="p-8">
              {/* File Preview */}
              <div className="flex items-center justify-between bg-gray-50 rounded-lg p-4 mb-6">
                <div className="flex items-center flex-1">
                  <FileText className="w-10 h-10 text-blue-600 mr-4" />
                  <div className="flex-1">
                    <h4 className="font-semibold text-gray-900">{file.name}</h4>
                    <p className="text-sm text-gray-600">{formatFileSize(file.size)}</p>
                  </div>
                </div>
                <button
                  onClick={removeFile}
                  className="ml-4 p-2 text-gray-400 hover:text-red-600 transition"
                >
                  <X className="w-5 h-5" />
                </button>
              </div>

              {/* Upload Button */}
              <button
                onClick={handleUpload}
                disabled={uploading}
                className="w-full bg-blue-600 text-white py-4 rounded-lg font-semibold hover:bg-blue-700 transition disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center"
              >
                {uploading ? (
                  <>
                    <Loader className="w-5 h-5 mr-2 animate-spin" />
                    Subiendo y Analizando...
                  </>
                ) : (
                  <>
                    <Upload className="w-5 h-5 mr-2" />
                    Subir y Analizar Documento
                  </>
                )}
              </button>

              {uploading && (
                <div className="mt-4">
                  <div className="h-2 bg-gray-200 rounded-full overflow-hidden">
                    <div className="h-full bg-blue-600 animate-pulse" style={{ width: '100%' }} />
                  </div>
                  <p className="text-sm text-gray-600 text-center mt-2">
                    Subiendo archivo y encolando análisis...
                  </p>
                </div>
              )}
            </div>
          )}
        </div>

        {/* Info Card */}
        <div className="mt-8 bg-white rounded-lg shadow p-6">
          <h3 className="font-semibold text-gray-900 mb-4">¿Qué sucede después?</h3>
          <div className="space-y-3">
            <div className="flex items-start">
              <div className="flex-shrink-0 w-8 h-8 bg-blue-100 rounded-full flex items-center justify-center mr-3">
                <span className="text-sm font-semibold text-blue-600">1</span>
              </div>
              <div>
                <h4 className="text-sm font-semibold text-gray-900">Extracción de Texto</h4>
                <p className="text-sm text-gray-600">El sistema lee tu documento (10-30s)</p>
              </div>
            </div>
            <div className="flex items-start">
              <div className="flex-shrink-0 w-8 h-8 bg-blue-100 rounded-full flex items-center justify-center mr-3">
                <span className="text-sm font-semibold text-blue-600">2</span>
              </div>
              <div>
                <h4 className="text-sm font-semibold text-gray-900">Análisis NLP</h4>
                <p className="text-sm text-gray-600">Análisis lingüístico del contenido (30-60s)</p>
              </div>
            </div>
            <div className="flex items-start">
              <div className="flex-shrink-0 w-8 h-8 bg-blue-100 rounded-full flex items-center justify-center mr-3">
                <span className="text-sm font-semibold text-blue-600">3</span>
              </div>
              <div>
                <h4 className="text-sm font-semibold text-gray-900">Evaluación COCOCYS</h4>
                <p className="text-sm text-gray-600">Calificación en 3 niveles (30-60s)</p>
              </div>
            </div>
            <div className="flex items-start">
              <div className="flex-shrink-0 w-8 h-8 bg-blue-100 rounded-full flex items-center justify-center mr-3">
                <span className="text-sm font-semibold text-blue-600">4</span>
              </div>
              <div>
                <h4 className="text-sm font-semibold text-gray-900">Retroalimentación IA</h4>
                <p className="text-sm text-gray-600">Generación de recomendaciones (20-40s)</p>
              </div>
            </div>
          </div>
          <div className="mt-4 pt-4 border-t border-gray-200">
            <p className="text-sm text-gray-600">
              <span className="font-semibold">Tiempo total:</span> 2-3 minutos aproximadamente
            </p>
          </div>
        </div>
      </main>
    </div>
  );
}
