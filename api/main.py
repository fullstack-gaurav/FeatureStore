from fastapi import FastAPI, Depends, HTTPException, UploadFile, File, BackgroundTasks
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from typing import Dict, List, Any, Optional
import logging
from pathlib import Path
import shutil

from database import get_db, init_db, CustomerFeature
from ingestion.api_ingestion import APIIngestion
from ingestion.excel_ingestion import ExcelIngestion
from config import settings

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Feature Store API",
    description="Online feature store with multi-source data ingestion",
    version="1.0.0"
)

# Initialize database on startup
@app.on_event("startup")
async def startup_event():
    init_db()
    logger.info("Feature Store API started and database initialized")


@app.get("/")
async def root():
    return {
        "message": "Feature Store API",
        "version": "1.0.0",
        "endpoints": {
            "get_customer_features": "/api/v1/customers/{customer_id}/features",
            "ingest_from_api": "/api/v1/ingest/api/{customer_id}",
            "ingest_from_excel": "/api/v1/ingest/excel"
        }
    }


@app.get("/api/v1/customers/{customer_id}/features")
async def get_customer_features(
    customer_id: str,
    db: Session = Depends(get_db),
    format: Optional[str] = "json"
) -> Dict[str, Any]:
    try:
        # Query all features for the customer
        features = db.query(CustomerFeature).filter(
            CustomerFeature.customer_id == customer_id
        ).all()
        
        if not features:
            raise HTTPException(
                status_code=404,
                detail=f"No features found for customer_id: {customer_id}"
            )
        
        if format == "flat":
            # Return flat dictionary format
            result = {
                "customer_id": customer_id,
                "features": {}
            }
            
            for feature in features:
                # Convert value based on type
                value = feature.feature_value
                if feature.feature_type == "numeric":
                    try:
                        value = float(feature.feature_value) if '.' in feature.feature_value else int(feature.feature_value)
                    except:
                        pass
                elif feature.feature_type == "boolean":
                    value = feature.feature_value.lower() == "true"
                elif feature.feature_type == "json":
                    import json
                    value = json.loads(feature.feature_value)
                
                result["features"][feature.feature_name] = {
                    "value": value,
                    "type": feature.feature_type,
                    "source": feature.source,
                    "last_updated": feature.ingestion_timestamp.isoformat()
                }
            
            return result
        else:
            # Return structured format with metadata
            result = {
                "customer_id": customer_id,
                "features": [],
                "summary": {
                    "total_features": len(features),
                    "sources": {}
                }
            }
            
            for feature in features:
                # Convert value based on type
                value = feature.feature_value
                if feature.feature_type == "numeric":
                    try:
                        value = float(feature.feature_value) if '.' in feature.feature_value else int(feature.feature_value)
                    except:
                        pass
                elif feature.feature_type == "boolean":
                    value = feature.feature_value.lower() == "true"
                elif feature.feature_type == "json":
                    import json
                    value = json.loads(feature.feature_value)
                
                feature_data = {
                    "name": feature.feature_name,
                    "value": value,
                    "type": feature.feature_type,
                    "source": feature.source,
                    "source_timestamp": feature.source_timestamp.isoformat(),
                    "ingestion_timestamp": feature.ingestion_timestamp.isoformat(),
                    "metadata": feature.metadata
                }
                result["features"].append(feature_data)
                
                # Update summary
                if feature.source not in result["summary"]["sources"]:
                    result["summary"]["sources"][feature.source] = 0
                result["summary"]["sources"][feature.source] += 1
            
            return result
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving features for customer {customer_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v1/ingest/api/{customer_id}")
async def ingest_from_api(
    customer_id: str,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    try:
        api_ingestion = APIIngestion()
        
        # Ingest data
        count = await api_ingestion.ingest_customer_data(customer_id, db)
        
        await api_ingestion.close()
        
        return {
            "status": "success",
            "customer_id": customer_id,
            "features_ingested": count,
            "source": "api"
        }
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error ingesting from API for customer {customer_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v1/ingest/excel")
async def ingest_from_excel(
    file: UploadFile = File(...),
    customer_id_column: str = "customer_id",
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    try:
        # Validate file type
        if not file.filename.endswith(('.xlsx', '.xls')):
            raise HTTPException(
                status_code=400,
                detail="File must be an Excel file (.xlsx or .xls)"
            )
        
        # Save uploaded file temporarily
        upload_path = Path(settings.excel_upload_path)
        file_path = upload_path / file.filename
        
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        try:
            # Ingest data
            excel_ingestion = ExcelIngestion()
            stats = excel_ingestion.ingest_excel_data(
                str(file_path),
                db,
                customer_id_column=customer_id_column
            )
            
            return {
                "status": "success",
                "file": file.filename,
                "statistics": stats,
                "source": "excel"
            }
        finally:
            # Clean up uploaded file
            if file_path.exists():
                file_path.unlink()
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error ingesting Excel file: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/health")
async def health_check():
    return {"status": "healthy"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=settings.api_host, port=settings.api_port)

