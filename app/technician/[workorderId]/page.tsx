"use client"

import type React from "react"

import { useState, useEffect } from "react"
import { useParams, useRouter } from "next/navigation"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import { Badge } from "@/components/ui/badge"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Textarea } from "@/components/ui/textarea"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { Droplets, ArrowLeft, Upload, Play, CheckCircle, AlertCircle, Users, Sparkles, Send, Save } from "lucide-react"
import Link from "next/link"
import { api, type WorkOrder } from "@/lib/api"
import { useToast } from "@/hooks/use-toast"
import { useAuth } from "@/lib/auth-context"

export default function WorkOrderDetail() {
  const params = useParams()
  const router = useRouter()
  const { toast } = useToast()
  const { technicianEmail, isAuthenticated } = useAuth()
  const workorderId = params.workorderId as string

  const [workOrder, setWorkOrder] = useState<WorkOrder | null>(null)
  const [loading, setLoading] = useState(true)
  const [uploading, setUploading] = useState(false)
  const [starting, setStarting] = useState(false)
  const [selectedFile, setSelectedFile] = useState<File | null>(null)

  // Fix Description State
  const [fixDescription, setFixDescription] = useState("")
  const [savingFixDescription, setSavingFixDescription] = useState(false)

  // External Request State
  const [showExternalRequest, setShowExternalRequest] = useState(false)
  const [department, setDepartment] = useState("")
  const [description, setDescription] = useState("")
  const [summary, setSummary] = useState("")
  const [summarizing, setSummarizing] = useState(false)
  const [submittingRequest, setSubmittingRequest] = useState(false)

  // Redirect to login if not authenticated
  useEffect(() => {
    if (!isAuthenticated) {
      router.push("/technician/login")
    }
  }, [isAuthenticated, router])

  useEffect(() => {
    if (isAuthenticated && technicianEmail) {
      fetchWorkOrder()
    }
  }, [workorderId, isAuthenticated, technicianEmail])

  const fetchWorkOrder = async () => {
    if (!technicianEmail) return
    
    try {
      const response = await api.getWorkOrders(technicianEmail)
      const wo = response.workorders.find((w) => w.WORKORDER_ID === workorderId)

      if (wo) {
        setWorkOrder(wo)
        if (wo.FIX_DESCRIPTION) {
          setFixDescription(wo.FIX_DESCRIPTION)
        }
      } else {
        toast({
          title: "Work order not found",
          description: "The requested work order does not exist or is not assigned to you.",
          variant: "destructive",
        })
      }
    } catch (error) {
      console.error("Failed to fetch work order:", error)
      toast({
        title: "Error",
        description: "Failed to load work order details.",
        variant: "destructive",
      })
    } finally {
      setLoading(false)
    }
  }

  const handleStartWorkOrder = async () => {
    setStarting(true)
    try {
      await api.startWorkOrder(workorderId)
      toast({
        title: "Work order started",
        description: "You can now begin working on this maintenance task.",
      })
      // Refresh work order
      await fetchWorkOrder()
    } catch (error) {
      console.error("Failed to start work order:", error)
      toast({
        title: "Error",
        description: "Failed to start work order.",
        variant: "destructive",
      })
    } finally {
      setStarting(false)
    }
  }

  const handleSaveFixDescription = async () => {
    if (!fixDescription.trim()) {
      toast({
        title: "Empty Description",
        description: "Please enter a description of your fix.",
        variant: "destructive",
      })
      return
    }

    setSavingFixDescription(true)
    try {
      await api.updateFixDescription(workorderId, fixDescription)
      toast({
        title: "Description Saved",
        description: "Your fix description has been updated.",
      })
      // Refresh work order
      await fetchWorkOrder()
    } catch (error) {
      console.error("Failed to save fix description:", error)
      toast({
        title: "Error",
        description: "Failed to save fix description.",
        variant: "destructive",
      })
    } finally {
      setSavingFixDescription(false)
    }
  }

  const handleSummarize = async () => {
    if (!department || !description) {
      toast({
        title: "Missing Information",
        description: "Please select a department and provide a description.",
        variant: "destructive",
      })
      return
    }

    setSummarizing(true)
    try {
      const result = await api.summarizeRequest(department, description)
      setSummary(result.summary)
      toast({
        title: "Summary Generated",
        description: "AI has summarized your request into technical terms.",
      })
    } catch (error) {
      console.error("Failed to summarize:", error)
      toast({
        title: "Error",
        description: "Failed to generate summary.",
        variant: "destructive",
      })
    } finally {
      setSummarizing(false)
    }
  }

  const handleSubmitRequest = async () => {
    if (!department || !summary) {
      toast({
        title: "Missing Information",
        description: "Please generate a summary before submitting.",
        variant: "destructive",
      })
      return
    }

    setSubmittingRequest(true)
    try {
      await api.createExternalRequest(workorderId, department, summary)
      toast({
        title: "Request Submitted",
        description: `Assistance request sent to ${department}.`,
      })
      setShowExternalRequest(false)
      setDepartment("")
      setDescription("")
      setSummary("")
      // Refresh work order to show updated notes/status
      await fetchWorkOrder()
    } catch (error) {
      console.error("Failed to submit request:", error)
      toast({
        title: "Error",
        description: "Failed to submit assistance request.",
        variant: "destructive",
      })
    } finally {
      setSubmittingRequest(false)
    }
  }

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      setSelectedFile(e.target.files[0])
    }
  }

  const handleUploadImage = async () => {
    if (!selectedFile || !technicianEmail) {
      toast({
        title: "No image selected",
        description: "Please select an image to upload.",
        variant: "destructive",
      })
      return
    }

    setUploading(true)
    try {
      // Pass fixDescription to ensure it's saved even if user forgot to click "Save Description"
      const result = await api.uploadImage(workorderId, selectedFile, technicianEmail, fixDescription)
      
      const probabilityPercentage = (result.ai_raw_probability * 100).toFixed(1);

      if (result.ai_leak_detected) {
        toast({
          title: "Leak Still Detected",
          description: `${result.qa_message || "AI detected leak still present."} (Probability: ${probabilityPercentage}%)`,
          variant: "destructive",
        })
      } else {
        toast({
          title: "Verification Successful!",
          description: `${result.qa_message || "QA verification passed!"} (Probability: ${probabilityPercentage}%)`,
        })
      }

      // Refresh work order
      await fetchWorkOrder()

      // If completed, redirect back to list after showing success message
      if (result.status === "COMPLETED") {
        setTimeout(() => {
          router.push("/technician")
        }, 2000)
      }
    } catch (error) {
      console.error("Failed to upload image:", error)
      toast({
        title: "Upload failed",
        description: "Failed to upload and process image.",
        variant: "destructive",
      })
    } finally {
      setUploading(false)
      setSelectedFile(null)
    }
  }

  const getStatusColor = (status: string) => {
    switch (status) {
      case "PENDING":
        return "bg-yellow-500/10 text-yellow-600 border-yellow-500/20"
      case "IN_PROGRESS":
        return "bg-blue-500/10 text-blue-600 border-blue-500/20"
      case "COMPLETED":
        return "bg-green-500/10 text-green-600 border-green-500/20"
      case "NEEDS_REVIEW":
        return "bg-orange-500/10 text-orange-600 border-orange-500/20"
      default:
        return "bg-muted text-muted-foreground border-border"
    }
  }

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleString()
  }

  const getProbabilityFromNotes = (notes: string | undefined) => {
    if (!notes) return null;
    const match = notes.match(/Probability: (\d+\.?\d*)%/);
    if (match && match[1]) {
      return parseFloat(match[1]);
    }
    return null;
  };

  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-background">
        <div className="text-muted-foreground">Loading work order...</div>
      </div>
    )
  }

  if (!workOrder) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-background">
        <div className="text-center">
          <AlertCircle className="mx-auto h-12 w-12 text-destructive" />
          <p className="mt-4 font-medium text-foreground">Work order not found</p>
          <Link href="/technician">
            <Button className="mt-4">Back to Work Orders</Button>
          </Link>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-background">
      {/* Header */}
      <header className="hidden lg:block border-b border-border bg-card">
        <div className="container mx-auto px-6 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-primary">
                <Droplets className="h-6 w-6 text-primary-foreground" />
              </div>
              <div>
                <h1 className="text-xl font-bold text-foreground">Rapid Seal</h1>
                <p className="text-sm text-muted-foreground">Work Order Details</p>
              </div>
            </div>

            <Link href="/technician">
              <Button variant="outline">
                <ArrowLeft className="mr-2 h-4 w-4" />
                Back to List
              </Button>
            </Link>
          </div>
        </div>
      </header>

      <main className="container mx-auto px-4 lg:px-6 py-4 lg:py-8">
        {/* Mobile Back Button */}
        <div className="lg:hidden mb-4">
            <Link href="/technician">
              <Button variant="ghost" size="sm" className="-ml-2 text-muted-foreground">
                <ArrowLeft className="mr-2 h-4 w-4" />
                Back to Work Orders
              </Button>
            </Link>
        </div>

        {/* Work Order Header */}
        <div className="mb-6 lg:mb-8">
          <div className="flex flex-col lg:flex-row lg:items-center gap-2 lg:gap-4">
            <h2 className="text-2xl lg:text-3xl font-bold text-foreground">{workOrder.WORKORDER_ID}</h2>
            <Badge className={`w-fit ${getStatusColor(workOrder.STATUS)}`}>{workOrder.STATUS.replace("_", " ")}</Badge>
          </div>
          <p className="mt-1 lg:mt-2 text-sm lg:text-base text-muted-foreground">Segment: {workOrder.SEGMENT_ID}</p>
        </div>

        <div className="grid gap-6 lg:grid-cols-2">
          {/* Work Order Information */}
          <Card>
            <CardHeader>
              <CardTitle>Work Order Information</CardTitle>
              <CardDescription>Details and timeline</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div>
                <Label className="text-muted-foreground">Work Order ID</Label>
                <p className="mt-1 font-medium text-foreground">{workOrder.WORKORDER_ID}</p>
              </div>

              <div>
                <Label className="text-muted-foreground">Segment ID</Label>
                <p className="mt-1 font-medium text-foreground">{workOrder.SEGMENT_ID}</p>
              </div>

              <div>
                <Label className="text-muted-foreground">Alert ID</Label>
                <p className="mt-1 font-medium text-foreground">{workOrder.ALERT_ID}</p>
              </div>

              <div>
                <Label className="text-muted-foreground">Assigned To</Label>
                <p className="mt-1 font-medium text-foreground">{workOrder.ASSIGNED_TO}</p>
              </div>

              <div>
                <Label className="text-muted-foreground">Created</Label>
                <p className="mt-1 font-medium text-foreground">{formatDate(workOrder.CREATED_TS)}</p>
              </div>

              {workOrder.START_TS && (
                <div>
                  <Label className="text-muted-foreground">Started</Label>
                  <p className="mt-1 font-medium text-foreground">{formatDate(workOrder.START_TS)}</p>
                </div>
              )}

              {workOrder.CLOSED_TS && (
                <div>
                  <Label className="text-muted-foreground">Closed</Label>
                  <p className="mt-1 font-medium text-foreground">{formatDate(workOrder.CLOSED_TS)}</p>
                </div>
              )}

              {workOrder.NOTES && (
                <div>
                  <Label className="text-muted-foreground">Notes</Label>
                  <div className="mt-1 rounded-md bg-muted p-3 text-sm text-foreground">{workOrder.NOTES}</div>
                </div>
              )}
            </CardContent>
          </Card>

          {/* Actions */}
          <div className="space-y-6">
            {/* Start Work Order */}
            {workOrder.STATUS === "PENDING" && (
              <Card>
                <CardHeader>
                  <CardTitle>Start Work Order</CardTitle>
                  <CardDescription>Begin working on this maintenance task</CardDescription>
                </CardHeader>
                <CardContent>
                  <Button onClick={handleStartWorkOrder} disabled={starting} className="w-full">
                    <Play className="mr-2 h-4 w-4" />
                    {starting ? "Starting..." : "Start Work Order"}
                  </Button>
                </CardContent>
              </Card>
            )}

            {/* External Liaison / Assistance Request */}
            {(workOrder.STATUS === "IN_PROGRESS" || workOrder.STATUS === "NEEDS_REVIEW") && (
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <Users className="h-5 w-5 text-blue-600" />
                    External Assistance
                  </CardTitle>
                  <CardDescription>Request support from other departments</CardDescription>
                </CardHeader>
                <CardContent className="space-y-4">
                  {workOrder.NOTES && workOrder.NOTES.includes("Awaiting response") ? (
                    <div className="rounded-lg border border-blue-500/20 bg-blue-500/5 p-4">
                      <div className="flex items-start gap-3">
                        <div className="relative flex h-3 w-3 mt-1.5">
                          <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-blue-400 opacity-75"></span>
                          <span className="relative inline-flex rounded-full h-3 w-3 bg-blue-500"></span>
                        </div>
                        <div>
                          <p className="font-medium text-blue-700">Request Active</p>
                          <p className="text-sm text-blue-600/80 mt-1">{workOrder.NOTES}</p>
                        </div>
                      </div>
                    </div>
                  ) : (
                    !showExternalRequest ? (
                      <Button 
                        variant="outline" 
                        onClick={() => setShowExternalRequest(true)} 
                        className="w-full border-blue-200 hover:bg-blue-50 text-blue-700"
                      >
                        <Users className="mr-2 h-4 w-4" />
                        Request External Assistance
                      </Button>
                    ) : (
                      <div className="space-y-4 animate-in fade-in slide-in-from-top-2 duration-300">
                        <div className="space-y-2">
                          <Label>Department</Label>
                          <Select value={department} onValueChange={setDepartment}>
                            <SelectTrigger>
                              <SelectValue placeholder="Select Department" />
                            </SelectTrigger>
                            <SelectContent>
                              <SelectItem value="Police Department">Police Department (Traffic/Crowd)</SelectItem>
                              <SelectItem value="Fire Department">Fire Department (Safety/Hazmat)</SelectItem>
                              <SelectItem value="Public Works">Public Works (Road Closure)</SelectItem>
                              <SelectItem value="Electrical Utility">Electrical Utility (Power Lines)</SelectItem>
                            </SelectContent>
                          </Select>
                        </div>

                        <div className="space-y-2">
                          <Label>Situation Description</Label>
                          <Textarea 
                            placeholder="Describe why assistance is needed..." 
                            value={description}
                            onChange={(e) => setDescription(e.target.value)}
                            className="min-h-[100px]"
                          />
                        </div>

                        <Button 
                          onClick={handleSummarize} 
                          disabled={summarizing || !description || !department}
                          variant="secondary"
                          className="w-full bg-purple-50 text-purple-700 hover:bg-purple-100 border border-purple-200"
                        >
                          <Sparkles className="mr-2 h-4 w-4" />
                          {summarizing ? "AI Summarizing..." : "AI Summarize Request"}
                        </Button>

                        {summary && (
                          <div className="space-y-2">
                            <Label className="text-purple-700">Technical Summary (Preview)</Label>
                            <div className="rounded-md bg-purple-50/50 p-3 text-sm text-slate-700 border border-purple-100 italic">
                              "{summary}"
                            </div>
                            
                            <div className="flex gap-2 pt-2">
                              <Button 
                                variant="outline" 
                                onClick={() => setShowExternalRequest(false)}
                                className="flex-1"
                              >
                                Cancel
                              </Button>
                              <Button 
                                onClick={handleSubmitRequest} 
                                disabled={submittingRequest}
                                className="flex-1 bg-blue-600 hover:bg-blue-700"
                              >
                                <Send className="mr-2 h-4 w-4" />
                                {submittingRequest ? "Sending..." : "Submit Request"}
                              </Button>
                            </div>
                          </div>
                        )}
                      </div>
                    )
                  )}
                </CardContent>
              </Card>
            )}

            {/* Fix Description (Personal Notes) */}
            {(workOrder.STATUS === "IN_PROGRESS" || workOrder.STATUS === "NEEDS_REVIEW") && (
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <Save className="h-5 w-5 text-blue-600" />
                    Fix Description
                  </CardTitle>
                  <CardDescription>Describe the repairs performed (Personal Notes)</CardDescription>
                </CardHeader>
                <CardContent className="space-y-4">
                  <div className="space-y-2">
                    <Label htmlFor="fix-description">Description</Label>
                    <Textarea 
                      id="fix-description"
                      placeholder="Enter details about the fix..." 
                      value={fixDescription}
                      onChange={(e) => setFixDescription(e.target.value)}
                      className="min-h-[100px]"
                    />
                  </div>
                  <Button 
                    onClick={handleSaveFixDescription} 
                    disabled={savingFixDescription || !fixDescription.trim()}
                    className="w-full"
                    variant="outline"
                  >
                    <Save className="mr-2 h-4 w-4" />
                    {savingFixDescription ? "Saving..." : "Save Description"}
                  </Button>
                </CardContent>
              </Card>
            )}

            {/* Upload Photo for QA */}
            {(workOrder.STATUS === "IN_PROGRESS" || workOrder.STATUS === "NEEDS_REVIEW") && (
              <Card>
                <CardHeader>
                  <CardTitle>
                    {workOrder.STATUS === "NEEDS_REVIEW" ? "Re-upload Repair Photo" : "Upload Repair Photo"}
                  </CardTitle>
                  <CardDescription>
                    {workOrder.STATUS === "NEEDS_REVIEW" 
                      ? "The previous image showed the leak was still present. Please upload a new image after additional repairs."
                      : "Upload an image for AI-powered QA verification"
                    }
                  </CardDescription>
                </CardHeader>
                <CardContent className="space-y-4">
                  {workOrder.STATUS === "NEEDS_REVIEW" && (
                    <div className="rounded-lg border border-orange-500/20 bg-orange-500/5 p-3">
                      <div className="flex items-start gap-2">
                        <AlertCircle className="h-5 w-5 text-orange-600 mt-0.5" />
                        <div>
                          <p className="text-sm font-medium text-orange-600">Manual Review Required</p>
                          <p className="text-xs text-orange-600/80 mt-1">
                            The AI detected the leak is still present in the uploaded image. Please perform additional repairs and upload a new verification image.
                          </p>
                        </div>
                      </div>
                    </div>
                  )}
                  
                  <div>
                    <Label htmlFor="image">Select Image</Label>
                    <Input id="image" type="file" accept="image/*" onChange={handleFileChange} className="mt-2" />
                    {selectedFile && (
                      <p className="mt-2 text-sm text-muted-foreground">Selected: {selectedFile.name}</p>
                    )}
                  </div>

                  <Button onClick={handleUploadImage} disabled={!selectedFile || uploading} className="w-full">
                    <Upload className="mr-2 h-4 w-4" />
                    {uploading ? "Uploading..." : workOrder.STATUS === "NEEDS_REVIEW" ? "Re-upload & Verify" : "Upload & Verify"}
                  </Button>

                  <p className="text-xs text-muted-foreground">
                    {workOrder.STATUS === "NEEDS_REVIEW" 
                      ? "💡 Tips: Upload 'Pipe2.jpg' for a successful verification (demo). The AI will analyze the image to verify if the leak has been fixed."
                      : "The AI model will analyze the image to verify if the leak has been fixed. If verified, the work order will be automatically completed."
                    }
                  </p>
                </CardContent>
              </Card>
            )}

            {/* Needs Review Status */}
            {workOrder.STATUS === "NEEDS_REVIEW" && (
              <Card className="border-orange-500/20 bg-orange-500/5">
                <CardHeader>
                  <div className="flex items-center gap-3">
                    <AlertCircle className="h-6 w-6 text-orange-600" />
                    <div>
                      <CardTitle className="text-orange-600">Manual Review Required</CardTitle>
                      <CardDescription>QA verification detected leak still present</CardDescription>
                    </div>
                  </div>
                </CardHeader>
                <CardContent>
                  <div className="space-y-2 text-sm">
                    <p className="text-orange-800 dark:text-orange-200">
                      The AI-powered quality assurance system detected that the pipe leak is still present in the uploaded repair image.
                    </p>
                    
                    {workOrder.NOTES && (
                      <div className="mt-4 rounded-md bg-background/50 p-3 border border-orange-500/20">
                        <p className="font-medium text-orange-700 dark:text-orange-300">QA Analysis:</p>
                        <p className="mt-1 text-xs text-orange-600 dark:text-orange-400">{workOrder.NOTES}</p>
                        
                        {(() => {
                          const prob = getProbabilityFromNotes(workOrder.NOTES);
                          if (prob !== null) {
                            return (
                              <div className="mt-3 space-y-1.5">
                                <div className="flex justify-between text-xs font-medium text-orange-700">
                                  <span>Leak Probability</span>
                                  <span>{prob}%</span>
                                </div>
                                <div className="h-2.5 w-full overflow-hidden rounded-full bg-orange-200/50">
                                  <div 
                                    className="h-full bg-orange-500 transition-all duration-500 ease-in-out" 
                                    style={{ width: `${prob}%` }} 
                                  />
                                </div>
                              </div>
                            );
                          }
                          return null;
                        })()}
                      </div>
                    )}

                    <div className="mt-4 rounded-md bg-background/50 p-3 border border-orange-500/20">
                      <p className="font-medium text-orange-700 dark:text-orange-300">Next Steps:</p>
                      <ul className="mt-2 space-y-1 text-orange-600 dark:text-orange-400 text-xs list-disc list-inside">
                        <li>Perform additional repairs on the pipe</li>
                        <li>Upload a new verification image using the form above</li>
                        <li>The AI will re-verify the repair work</li>
                        <li>Work order will auto-complete if verification passes</li>
                      </ul>
                    </div>
                  </div>
                </CardContent>
              </Card>
            )}

            {/* Completed Status */}
            {workOrder.STATUS === "COMPLETED" && (
              <Card className="border-green-500/20 bg-green-500/5">
                <CardHeader>
                  <div className="flex items-center gap-3">
                    <CheckCircle className="h-6 w-6 text-green-600" />
                    <div>
                      <CardTitle className="text-green-600">Work Order Completed</CardTitle>
                      <CardDescription>This maintenance task has been successfully completed</CardDescription>
                    </div>
                  </div>
                </CardHeader>
                <CardContent>
                  <div className="space-y-2 text-sm">
                    <p className="text-green-800 dark:text-green-200">
                      The AI-powered quality assurance system has verified that the pipe leak has been successfully repaired.
                    </p>
                    {workOrder.NOTES && (
                      <div className="mt-4 rounded-md bg-background/50 p-3 border border-green-500/20">
                        <p className="font-medium text-green-700 dark:text-green-300">Completion Notes:</p>
                        <p className="mt-1 text-xs text-green-600 dark:text-green-400">{workOrder.NOTES}</p>
                        
                        {(() => {
                          const prob = getProbabilityFromNotes(workOrder.NOTES);
                          if (prob !== null) {
                            return (
                              <div className="mt-3 space-y-1.5">
                                <div className="flex justify-between text-xs font-medium text-green-700">
                                  <span>Leak Probability</span>
                                  <span>{prob}%</span>
                                </div>
                                <div className="h-2.5 w-full overflow-hidden rounded-full bg-green-200/50">
                                  <div 
                                    className="h-full bg-green-500 transition-all duration-500 ease-in-out" 
                                    style={{ width: `${prob}%` }} 
                                  />
                                </div>
                              </div>
                            );
                          }
                          return null;
                        })()}
                      </div>
                    )}
                  </div>
                </CardContent>
              </Card>
            )}

            {/* Completed Work Order Details (Fix Description & Image) */}
            {workOrder.STATUS === "COMPLETED" && (
              <div className="space-y-6">
                {/* Fix Description Section */}
                {workOrder.FIX_DESCRIPTION && (
                  <Card>
                    <CardHeader>
                      <CardTitle className="flex items-center gap-2">
                        <Save className="h-5 w-5 text-blue-600" />
                        Technician's Fix Description
                      </CardTitle>
                      <CardDescription>Details of the repair work performed</CardDescription>
                    </CardHeader>
                    <CardContent>
                      <div className="rounded-md bg-muted/50 p-4 border border-border">
                        <p className="text-sm text-foreground whitespace-pre-wrap leading-relaxed">{workOrder.FIX_DESCRIPTION}</p>
                      </div>
                    </CardContent>
                  </Card>
                )}

                {/* Verified Image Section */}
                {workOrder.IMAGE_URL && (
                  <Card>
                    <CardHeader>
                      <CardTitle className="flex items-center gap-2">
                        <CheckCircle className="h-5 w-5 text-green-600" />
                        Verified Repair Image
                      </CardTitle>
                      <CardDescription>Final image verified by AI QA system</CardDescription>
                    </CardHeader>
                    <CardContent>
                      <div className="overflow-hidden rounded-lg border border-border bg-muted/20">
                        {/* eslint-disable-next-line @next/next/no-img-element */}
                        <img 
                          src={workOrder.IMAGE_URL} 
                          alt="Verified Repair" 
                          className="h-64 w-full object-cover transition-all hover:scale-105"
                        />
                      </div>
                    </CardContent>
                  </Card>
                )}
              </div>
            )}
          </div>
        </div>
      </main>
    </div>
  )
}
