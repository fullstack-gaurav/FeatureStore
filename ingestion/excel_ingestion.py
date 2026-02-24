import pandas as pd
import logging
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime
from pathlib import Path
from sqlalchemy.orm import Session
from database import CustomerFeature
from config import settings

logger = logging.getLogger(__name__)


class ExcelIngestion:
    
    def __init__(self, upload_path: Optional[str] = None):
        self.upload_path = Path(upload_path or settings.excel_upload_path)
        self.upload_path.mkdir(parents=True, exist_ok=True)
    
    def read_excel_file(self, file_path: str) -> pd.DataFrame:
        try:
            try:
                df = pd.read_excel(file_path, engine='openpyxl')
            except:
                df = pd.read_excel(file_path, engine='xlrd')
            
            logger.info(f"Successfully read Excel file: {file_path}")
            return df
        except Exception as e:
            logger.error(f"Error reading Excel file {file_path}: {e}")
            raise
    
    def normalize_feature_value(self, value: Any) -> Tuple[str, str]:
        if pd.isna(value):
            return ("", "null")
        elif isinstance(value, (int, float)):
            return (str(value), "numeric")
        elif isinstance(value, bool):
            return (str(value), "boolean")
        elif isinstance(value, dict):
            import json
            return (json.dumps(value), "json")
        elif isinstance(value, list):
            import json
            return (json.dumps(value), "json")
        else:
            return (str(value), "text")
    
    def ingest_excel_data(
        self, 
        file_path: str, 
        db: Session,
        customer_id_column: str = "customer_id",
        sheet_name: Optional[str] = None
    ) -> Dict[str, int]:
        try:
            # Read Excel file
            df = self.read_excel_file(file_path)
            
            if customer_id_column not in df.columns:
                raise ValueError(f"Column '{customer_id_column}' not found in Excel file")
            
            ingestion_time = datetime.utcnow()
            stats = {"total_rows": len(df), "total_features": 0, "customers_processed": 0}
            
            # Process each row
            for idx, row in df.iterrows():
                customer_id = str(row[customer_id_column])
                stats["customers_processed"] += 1
                
                # Process each column as a feature (except customer_id column)
                for column_name in df.columns:
                    if column_name == customer_id_column:
                        continue
                    
                    feature_value = row[column_name]
                    normalized_value, feature_type = self.normalize_feature_value(feature_value)
                    
                    # Check if feature already exists
                    existing = db.query(CustomerFeature).filter(
                        CustomerFeature.customer_id == customer_id,
                        CustomerFeature.feature_name == column_name
                    ).first()
                    
                    if existing:
                        # Update existing feature
                        existing.feature_value = normalized_value
                        existing.feature_type = feature_type
                        existing.ingestion_timestamp = ingestion_time
                        existing.metadata = {
                            "source_file": file_path,
                            "row_index": int(idx)
                        }
                    else:
                        # Create new feature
                        feature = CustomerFeature(
                            customer_id=customer_id,
                            feature_name=column_name,
                            feature_value=normalized_value,
                            feature_type=feature_type,
                            source="excel",
                            source_timestamp=ingestion_time,
                            ingestion_timestamp=ingestion_time,
                            metadata={
                                "source_file": file_path,
                                "row_index": int(idx)
                            }
                        )
                        db.add(feature)
                    
                    stats["total_features"] += 1
            
            db.commit()
            logger.info(f"Successfully ingested Excel file: {file_path}. Stats: {stats}")
            return stats
            
        except Exception as e:
            db.rollback()
            logger.error(f"Error ingesting Excel file {file_path}: {e}")
            raise

