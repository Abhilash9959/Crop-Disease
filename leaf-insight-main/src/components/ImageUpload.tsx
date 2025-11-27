import React, { useRef, useState, useEffect } from 'react';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Upload, Camera, X, Image as ImageIcon } from 'lucide-react';
import { cn } from '@/lib/utils';
import { KnowledgeBase, KnowledgeBaseInfo } from '@/components/KnowledgeBase';

interface ImageUploadProps {
  onImageSelect: (file: File) => void;
  selectedImage?: string | null;
  isLoading?: boolean;
}

export const ImageUpload: React.FC<ImageUploadProps> = ({
  onImageSelect,
  selectedImage,
  isLoading
}) => {
  const fileInputRef = useRef<HTMLInputElement>(null);
  const cameraInputRef = useRef<HTMLInputElement>(null);
  const [isDragOver, setIsDragOver] = useState(false);
  const videoRef = useRef<HTMLVideoElement>(null);
  const [isCameraOpen, setIsCameraOpen] = useState(false);
  const streamRef = useRef<MediaStream | null>(null);
  const [localPreviewUrl, setLocalPreviewUrl] = useState<string | null>(null);
  const [internalLoading, setInternalLoading] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [cameraError, setCameraError] = useState<string | null>(null);

  type PredictionResult = {
    disease_name: string;
    symptoms: string[];
    causes: string[];
    solutions: string[];
    confidence?: number;
  } | null;

  const [prediction, setPrediction] = useState<PredictionResult>(null);

  const effectiveSelectedImage = selectedImage ?? localPreviewUrl;
  const loading = isLoading ?? internalLoading;

  const API_BASE = (import.meta as any)?.env?.VITE_API_URL ?? 'http://localhost:5001';
  const PREDICT_URL = `${API_BASE}/predict`;
  const ENABLE_INTERNAL_PREDICT = false; // Let parent handle prediction

  const handleFileSelect = (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (file && file.type.startsWith('image/')) {
      handleNewImage(file);
    }
  };

  const handleDragOver = (event: React.DragEvent) => {
    event.preventDefault();
    setIsDragOver(true);
  };

  const handleDragLeave = (event: React.DragEvent) => {
    event.preventDefault();
    setIsDragOver(false);
  };

  const handleDrop = (event: React.DragEvent) => {
    event.preventDefault();
    setIsDragOver(false);
    
    const file = event.dataTransfer.files?.[0];
    if (file && file.type.startsWith('image/')) {
      handleNewImage(file);
    }
  };

  const clearImage = () => {
    if (fileInputRef.current) fileInputRef.current.value = '';
    if (cameraInputRef.current) cameraInputRef.current.value = '';
    setLocalPreviewUrl(null);
    setPrediction(null);
    setErrorMessage(null);
  };

  const handleRetakePhoto = () => {
    clearImage();
    // Optionally open camera again
    if (navigator.mediaDevices?.getUserMedia) {
      openCamera();
    }
  };

  const handleReportIncorrect = () => {
    // Here you could implement reporting logic
    console.log('User reported incorrect prediction:', prediction);
    alert('Thank you for reporting this. We will review the prediction accuracy.');
  };

  const stopCamera = () => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
    }
    setIsCameraOpen(false);
    setCameraError(null);
  };

  const openCamera = async () => {
    console.log('Opening camera...');
    if (!navigator.mediaDevices?.getUserMedia) {
      setCameraError('Camera not supported on this device');
      cameraInputRef.current?.click();
      return;
    }

    try {
      setCameraError(null);
      console.log('Requesting camera permissions...');
      
      // Set camera open first so video element renders
      setIsCameraOpen(true);
      
      // Wait a bit for React to render the video element
      await new Promise(resolve => setTimeout(resolve, 100));
      
      // Try different camera constraints for better compatibility
      const constraints = {
        video: {
          facingMode: { ideal: 'environment' },
          width: { ideal: 1280, min: 640 },
          height: { ideal: 720, min: 480 },
          aspectRatio: { ideal: 16/9 }
        }
      };

      const stream = await navigator.mediaDevices.getUserMedia(constraints);
      console.log('Camera stream obtained:', stream);
      
      streamRef.current = stream;
      
      // Wait for video to be ready before showing camera
      if (videoRef.current) {
        console.log('Setting video srcObject...');
        videoRef.current.srcObject = stream;
        
        // Ensure video loads and plays
        videoRef.current.onloadedmetadata = () => {
          console.log('Video metadata loaded, attempting to play...');
          if (videoRef.current) {
            // Force video to play
            const playPromise = videoRef.current!.play();
            
            if (playPromise !== undefined) {
              playPromise.then(() => {
                console.log('Video playing successfully');
                console.log('Camera started successfully');
              }).catch((err) => {
                console.error('Error playing video:', err);
                setCameraError('Failed to start camera preview. Please try again.');
                stopCamera();
              });
            }
          }
        };
        
        videoRef.current.onerror = (e) => {
          console.error('Video error event:', e);
          setCameraError('Camera preview error');
          stopCamera();
        };

        // Add timeout fallback in case video doesn't load
        setTimeout(() => {
          if (videoRef.current?.readyState < 2) {
            console.log('Camera timeout, readyState:', videoRef.current?.readyState);
            setCameraError('Camera preview timeout. Please try again.');
            stopCamera();
          }
        }, 5000);
      } else {
        console.error('Video ref not available after setting camera open');
        setCameraError('Video element not found');
        stopCamera();
      }
    } catch (err: any) {
      console.error('Camera error:', err);
      // Reset camera state on error
      setIsCameraOpen(false);
      
      if (err.name === 'NotAllowedError') {
        setCameraError('Camera permission denied. Please allow camera access.');
      } else if (err.name === 'NotFoundError') {
        setCameraError('No camera found on this device.');
      } else if (err.name === 'NotReadableError') {
        setCameraError('Camera is already in use by another application.');
      } else if (err.name === 'OverconstrainedError') {
        setCameraError('Camera constraints not supported. Trying fallback...');
        // Try with basic constraints
        try {
          console.log('Trying basic camera constraints...');
          const basicStream = await navigator.mediaDevices.getUserMedia({ video: true });
          streamRef.current = basicStream;
          if (videoRef.current) {
            videoRef.current.srcObject = basicStream;
            videoRef.current.onloadedmetadata = () => {
              if (videoRef.current) {
                videoRef.current.play().then(() => {
                  console.log('Basic camera started successfully');
                }).catch(() => {
                  setCameraError('Failed to start camera with basic settings.');
                  stopCamera();
                });
              }
            };
          }
        } catch (fallbackErr) {
          console.error('Fallback camera failed:', fallbackErr);
          setCameraError('Camera failed to start. Please use file upload instead.');
          setTimeout(() => {
            cameraInputRef.current?.click();
          }, 2000);
        }
      } else {
        setCameraError('Failed to open camera. Please try again.');
      }
      
      // Fallback to file input if not handled above
      if (!streamRef.current) {
        setTimeout(() => {
          cameraInputRef.current?.click();
        }, 2000);
      }
    }
  };

  const capturePhoto = () => {
    const video = videoRef.current;
    if (!video) return;
    const canvas = document.createElement('canvas');
    canvas.width = video.videoWidth || 1280;
    canvas.height = video.videoHeight || 720;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
    canvas.toBlob(
      (blob) => {
        if (!blob) return;
        const file = new File([blob], `photo-${Date.now()}.jpeg`, {
          type: 'image/jpeg'
        });
        handleNewImage(file);
        stopCamera();
      },
      'image/jpeg',
      0.92
    );
  };

  const handleNewImage = async (file: File) => {
    setErrorMessage(null);
    setPrediction(null);
    const previewUrl = URL.createObjectURL(file);
    setLocalPreviewUrl(previewUrl);
    try {
      onImageSelect?.(file);
    } catch (_) {
      // ignore consumer errors
    }

    if (!ENABLE_INTERNAL_PREDICT) {
      // Parent (Index.tsx) will perform the API call
      return;
    }

    const form = new FormData();
    form.append('file', file);

    setInternalLoading(true);
    try {
      const response = await fetch(PREDICT_URL, {
        method: 'POST',
        body: form
      });
      if (!response.ok) {
        const message = `Upload failed (${response.status})`;
        throw new Error(message);
      }
      const data = await response.json();
      // Support backend_1 shape: { predictions, top_prediction, knowledge }
      if (Array.isArray(data?.predictions) && data?.top_prediction && data?.knowledge) {
        const top = data.top_prediction;
        const knowledge = data.knowledge;
        setPrediction({
          disease_name: top?.class_name ?? 'Unknown',
          symptoms: Array.isArray(knowledge?.symptoms) ? knowledge.symptoms : [],
          causes: Array.isArray(knowledge?.causes) ? knowledge.causes : [],
          solutions: Array.isArray(knowledge?.solutions) ? knowledge.solutions : [],
          confidence: typeof top?.confidence === 'number' ? top.confidence : undefined,
        });
      } else if (
        typeof data?.disease_name === 'string' &&
        Array.isArray(data?.symptoms) &&
        Array.isArray(data?.causes) &&
        Array.isArray(data?.solutions)
      ) {
        // Also support legacy flat shape
        setPrediction({
          disease_name: data.disease_name,
          symptoms: data.symptoms,
          causes: data.causes,
          solutions: data.solutions,
          confidence: data.confidence
        });
      } else {
        throw new Error('Unexpected response format');
      }
    } catch (err: any) {
      setErrorMessage(err?.message ?? 'Something went wrong while uploading');
    } finally {
      setInternalLoading(false);
    }
  };

  // Cleanup camera when component unmounts
  useEffect(() => {
    return () => {
      if (streamRef.current) {
        streamRef.current.getTracks().forEach((track) => track.stop());
      }
    };
  }, []);

  // Convert prediction to KnowledgeBaseInfo format
  const knowledgeBaseInfo: KnowledgeBaseInfo | null = prediction ? {
    disease_name: prediction.disease_name,
    symptoms: prediction.symptoms,
    causes: prediction.causes,
    treatments: prediction.solutions,
    confidence: prediction.confidence,
    severity: 'medium' // Default severity
  } : null;

  return (
    <Card className="w-full max-w-2xl mx-auto">
      <CardContent className="p-6">
        {/* Debug header */}
        {/* <div className="mb-4 p-2 bg-blue-50 rounded text-xs">
          <p>Debug: Camera Open: {isCameraOpen.toString()} | Has Stream: {(!!streamRef.current).toString()} | Video Ready: {videoRef.current?.readyState || 'N/A'}</p>
        </div> */}

        {effectiveSelectedImage ? (
          <div className="space-y-4">
            <div className="relative">
              <img
                src={effectiveSelectedImage}
                alt="Selected plant"
                className="w-full h-80 object-contain rounded-lg bg-muted"
              />
              {!loading && (
                <Button
                  onClick={clearImage}
                  variant="destructive"
                  size="icon"
                  className="absolute top-2 right-2"
                >
                  <X className="h-4 w-4" />
                </Button>
              )}
            </div>
            {loading && (
              <p className="text-sm text-muted-foreground">Analyzing image…</p>
            )}
            {errorMessage && (
              <p className="text-sm text-red-600">{errorMessage}</p>
            )}
            {prediction && (
              <KnowledgeBase
                info={knowledgeBaseInfo}
                isLoading={false}
                onRetakePhoto={handleRetakePhoto}
                onReportIncorrect={handleReportIncorrect}
              />
            )}
          </div>
        ) : (
          <div className="space-y-4">
            {/* Always render video element for camera */}
            {isCameraOpen && (
              <div className="relative">
                <video
                  ref={videoRef}
                  autoPlay
                  playsInline
                  muted
                  controls={false}
                  className="w-full h-80 object-cover rounded-lg bg-black"
                  style={{ backgroundColor: 'black' }}
                  onLoadStart={() => console.log('Video load started')}
                  onCanPlay={() => console.log('Video can play')}
                  onPlaying={() => console.log('Video is playing')}
                  onPause={() => console.log('Video paused')}
                  onEnded={() => console.log('Video ended')}
                />
                {cameraError && (
                  <div className="absolute inset-0 flex items-center justify-center bg-black/80 rounded-lg">
                    <div className="text-center text-white p-4">
                      <p className="text-sm">{cameraError}</p>
                    </div>
                  </div>
                )}
                {/* Debug info overlay */}
                <div className="absolute top-2 left-2 bg-black/70 text-white text-xs p-2 rounded">
                  Camera: {isCameraOpen ? 'Open' : 'Closed'} | 
                  Stream: {streamRef.current ? 'Active' : 'None'} | 
                  Video: {videoRef.current?.readyState || 'N/A'}
                </div>
              </div>
            )}

            {/* Camera controls */}
            {isCameraOpen && (
              <div className="flex gap-3 justify-center">
                <Button 
                  onClick={capturePhoto} 
                  className="flex-1 sm:flex-none"
                  disabled={!!cameraError}
                >
                  Capture
                </Button>
                <Button 
                  variant="outline" 
                  onClick={stopCamera} 
                  className="flex-1 sm:flex-none"
                >
                  Cancel
                </Button>
              </div>
            )}

            {/* Camera error message */}
            {isCameraOpen && cameraError && (
              <p className="text-sm text-red-600 text-center">{cameraError}</p>
            )}

            {/* Upload area - only show when camera is not open and no image is selected */}
            {!isCameraOpen && !effectiveSelectedImage && (
              <div
                className={cn(
                  "border-2 border-dashed border-border rounded-lg p-8 text-center transition-colors",
                  isDragOver && "border-primary bg-accent/50",
                  "hover:border-primary hover:bg-accent/20"
                )}
                onDragOver={handleDragOver}
                onDragLeave={handleDragLeave}
                onDrop={handleDrop}
              >
                <div className="flex flex-col items-center space-y-4">
                  <div className="w-16 h-16 rounded-full bg-primary/10 flex items-center justify-center">
                    <ImageIcon className="h-8 w-8 text-primary" />
                  </div>
                  
                  <div className="space-y-2">
                    <h3 className="font-semibold text-lg">Upload Plant Image</h3>
                    <p className="text-muted-foreground">
                      Drop an image here or choose from your device
                    </p>
                  </div>

                  <div className="flex flex-col sm:flex-row gap-3 w-full max-w-sm">
                    <Button
                      onClick={() => fileInputRef.current?.click()}
                      className="flex-1"
                      variant="outline"
                    >
                      <Upload className="h-4 w-4 mr-2" />
                      Choose File
                    </Button>
                    
                    <Button
                      onClick={openCamera}
                      className="flex-1"
                      variant="outline"
                    >
                      <Camera className="h-4 w-4 mr-2" />
                      Take Photo
                    </Button>
                  </div>

                  <p className="text-sm text-muted-foreground">
                    Supports JPG, PNG, WebP files
                  </p>
                </div>
              </div>
            )}
          </div>
        )}

        <input
          ref={fileInputRef}
          type="file"
          accept="image/*"
          onChange={handleFileSelect}
          className="hidden"
        />
        
        <input
          ref={cameraInputRef}
          type="file"
          accept="image/*"
          capture="environment"
          onChange={handleFileSelect}
          className="hidden"
        />
      </CardContent>
    </Card>
  );
};