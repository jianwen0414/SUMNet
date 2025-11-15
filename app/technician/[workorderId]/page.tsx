"use client"

import type React from "react"

import { useState, useEffect } from "react"
import { useParams, useRouter } from "next/navigation"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import { Badge } from "@/components/ui/badge"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Droplets, ArrowLeft, Upload, Play, CheckCircle, AlertCircle } from "lucide-react"
import Link from "next/link"
import { api, type WorkOrder } from "@/lib/api"
import { useToast } from "@/hooks/use-toast"

export default function WorkOrderDetail() {
  const params = useParams()
  const router = useRouter()
  const { toast } = useToast()
  const workorderId = params.workorderId as string

  const [workOrder, setWorkOrder] = useState<WorkOrder | null>(null)
  const [loading, setLoading] = useState(true)
  const [uploading, setUploading] = useState(false)
  const [starting, setStarting] = useState(false)
  const [selectedFile, setSelectedFile] = useState<File | null>(null)

  const technicianEmail = process.env.NEXT_PUBLIC_DEFAULT_TECHNICIAN || "tech@utility.com"

  useEffect(() => {
    fetchWorkOrder()
  }, [workorderId])

  const fetchWorkOrder = async () => {
    try {
      const response = await api.getWorkOrders(technicianEmail)
      const wo = response.workorders.find((w) => w.WORKORDER_ID === workorderId)

      if (wo) {
        setWorkOrder(wo)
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

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      setSelectedFile(e.target.files[0])
    }
  }

  const handleUploadImage = async () => {
    if (!selectedFile) {
      toast({
        title: "No image selected",
        description: "Please select an image to upload.",
        variant: "destructive",
      })
      return
    }

    setUploading(true)
    try {
      const result = await api.uploadImage(workorderId, selectedFile, technicianEmail)

      toast({
        title: "Image uploaded successfully",
        description: result.ai_leak_detected
          ? "AI detected leak still present. Manual review required."
          : "QA verification passed! Work order completed.",
      })

      // Refresh work order
      await fetchWorkOrder()

      // If completed, redirect back to list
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
      <header className="border-b border-border bg-card">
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

      <main className="container mx-auto px-6 py-8">
        {/* Work Order Header */}
        <div className="mb-8">
          <div className="flex items-center gap-4">
            <h2 className="text-3xl font-bold text-foreground">{workOrder.WORKORDER_ID}</h2>
            <Badge className={getStatusColor(workOrder.STATUS)}>{workOrder.STATUS.replace("_", " ")}</Badge>
          </div>
          <p className="mt-2 text-muted-foreground">Segment: {workOrder.SEGMENT_ID}</p>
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

            {/* Upload Photo for QA */}
            {(workOrder.STATUS === "IN_PROGRESS" || workOrder.STATUS === "NEEDS_REVIEW") && (
              <Card>
                <CardHeader>
                  <CardTitle>Upload Repair Photo</CardTitle>
                  <CardDescription>Upload an image for AI-powered QA verification</CardDescription>
                </CardHeader>
                <CardContent className="space-y-4">
                  <div>
                    <Label htmlFor="image">Select Image</Label>
                    <Input id="image" type="file" accept="image/*" onChange={handleFileChange} className="mt-2" />
                    {selectedFile && (
                      <p className="mt-2 text-sm text-muted-foreground">Selected: {selectedFile.name}</p>
                    )}
                  </div>

                  <Button onClick={handleUploadImage} disabled={!selectedFile || uploading} className="w-full">
                    <Upload className="mr-2 h-4 w-4" />
                    {uploading ? "Uploading..." : "Upload & Verify"}
                  </Button>

                  <p className="text-xs text-muted-foreground">
                    The AI model will analyze the image to verify if the leak has been fixed. If verified, the work
                    order will be automatically completed.
                  </p>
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
              </Card>
            )}
          </div>
        </div>
      </main>
    </div>
  )
}
