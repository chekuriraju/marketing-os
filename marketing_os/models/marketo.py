from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class MarketoLead(BaseModel):
    """Model representing a Marketo lead."""
    email: str = Field(..., description="Lead email address")
    firstName: Optional[str] = Field(None, description="Lead first name")
    lastName: Optional[str] = Field(None, description="Lead last name")
    company: Optional[str] = Field(None, description="Lead company")
    title: Optional[str] = Field(None, description="Lead job title")
    phone: Optional[str] = Field(None, description="Lead phone number")
    address: Optional[str] = Field(None, description="Lead street address")
    city: Optional[str] = Field(None, description="Lead city")
    state: Optional[str] = Field(None, description="Lead state/province")
    zipCode: Optional[str] = Field(None, description="Lead postal code")
    country: Optional[str] = Field(None, description="Lead country")
    website: Optional[str] = Field(None, description="Lead website")
    customFields: Optional[Dict[str, Any]] = Field(None, description="Custom field values")
    
    class Config:
        json_schema_extra = {
            "example": {
                "email": "lead@example.com",
                "firstName": "John",
                "lastName": "Doe",
                "company": "Acme Corp",
                "title": "Marketing Manager",
                "phone": "+1-555-0123",
                "city": "San Francisco",
                "state": "CA",
                "country": "USA"
            }
        }


class MarketoLeadQuery(BaseModel):
    """Model for querying Marketo leads."""
    leadId: Optional[int] = Field(None, description="Lead numeric ID")
    email: Optional[str] = Field(None, description="Lead email address")
    fields: Optional[List[str]] = Field(None, description="List of field names to retrieve")
    
    class Config:
        json_schema_extra = {
            "example": {
                "email": "lead@example.com",
                "fields": ["firstName", "lastName", "email", "company"]
            }
        }


class MarketoLeadCreateUpdate(BaseModel):
    """Model for creating or updating Marketo leads."""
    input: List[MarketoLead] = Field(..., description="Array of lead data to create/update")
    lookupField: Optional[str] = Field("email", description="Field to use for deduplication")
    partitionName: Optional[str] = Field(None, description="Marketo partition name")
    
    class Config:
        json_schema_extra = {
            "example": {
                "input": [
                    {
                        "email": "newlead@example.com",
                        "firstName": "Jane",
                        "lastName": "Smith",
                        "company": "Tech Corp"
                    }
                ],
                "lookupField": "email"
            }
        }


class MarketoFormQuery(BaseModel):
    """Model for querying Marketo forms."""
    maxReturn: Optional[int] = Field(20, description="Maximum forms to return")
    offset: Optional[int] = Field(0, description="Pagination offset")
    status: Optional[str] = Field(None, description="Form approval status filter (approved/draft)")
    
    class Config:
        json_schema_extra = {
            "example": {
                "maxReturn": 50,
                "offset": 0,
                "status": "approved"
            }
        }


class MarketoFormClone(BaseModel):
    """Model for cloning Marketo forms."""
    formId: int = Field(..., description="Source form ID to clone")
    name: str = Field(..., description="Name for the cloned form")
    description: Optional[str] = Field(None, description="Description for the cloned form")
    folderId: int = Field(..., description="Destination folder ID")
    
    class Config:
        json_schema_extra = {
            "example": {
                "formId": 1234,
                "name": "Cloned Form Name",
                "description": "Description of cloned form",
                "folderId": 567
            }
        }


class MarketoSmartListQuery(BaseModel):
    """Model for querying Marketo smart lists."""
    maxReturn: Optional[int] = Field(20, description="Maximum smart lists to return")
    offset: Optional[int] = Field(0, description="Pagination offset")
    
    class Config:
        json_schema_extra = {
            "example": {
                "maxReturn": 50,
                "offset": 0
            }
        }


class MarketoChannel(BaseModel):
    """Model representing a Marketo channel."""
    name: str = Field(..., description="Channel name")
    type: str = Field(..., description="Channel type")
    description: Optional[str] = Field(None, description="Channel description")
    applicationId: Optional[int] = Field(None, description="Application ID")
    
    class Config:
        json_schema_extra = {
            "example": {
                "name": "Email",
                "type": "Email",
                "description": "Email marketing channel"
            }
        }


class MarketoChannelQuery(BaseModel):
    """Model for querying Marketo channels."""
    maxReturn: Optional[int] = Field(20, description="Maximum channels to return")
    offset: Optional[int] = Field(0, description="Pagination offset")
    
    class Config:
        json_schema_extra = {
            "example": {
                "maxReturn": 50,
                "offset": 0
            }
        }


class MarketoProgramQuery(BaseModel):
    """Model for querying Marketo programs."""
    maxReturn: Optional[int] = Field(200, description="Maximum programs to return")
    offset: Optional[int] = Field(0, description="Pagination offset")
    filterType: Optional[str] = Field(None, description="Filter type (e.g., 'name')")
    filterValues: Optional[str] = Field(None, description="Filter values")
    earliestUpdatedAt: Optional[str] = Field(None, description="Earliest update timestamp filter")
    latestUpdatedAt: Optional[str] = Field(None, description="Latest update timestamp filter")
    
    class Config:
        json_schema_extra = {
            "example": {
                "maxReturn": 100,
                "offset": 0,
                "filterType": "name",
                "filterValues": "Q1 Campaign"
            }
        }


class MarketoProgramClone(BaseModel):
    """Model for cloning Marketo programs."""
    programId: int = Field(..., description="Source program ID to clone")
    name: str = Field(..., description="Name for the cloned program")
    description: Optional[str] = Field(None, description="Description for the cloned program")
    folderId: int = Field(..., description="Destination folder ID")
    
    class Config:
        json_schema_extra = {
            "example": {
                "programId": 1234,
                "name": "Q2 Campaign Clone",
                "description": "Cloned program for Q2",
                "folderId": 567
            }
        }


class MarketoEmailQuery(BaseModel):
    """Model for querying Marketo emails."""
    maxReturn: Optional[int] = Field(20, description="Maximum emails to return")
    offset: Optional[int] = Field(0, description="Pagination offset")
    status: Optional[str] = Field(None, description="Email status filter (approved/draft)")
    
    class Config:
        json_schema_extra = {
            "example": {
                "maxReturn": 50,
                "offset": 0,
                "status": "approved"
            }
        }


class MarketoEmailSendSample(BaseModel):
    """Model for sending sample Marketo emails."""
    emailId: int = Field(..., description="Email ID to send")
    emailAddress: str = Field(..., description="Recipient email address")
    textOnly: Optional[bool] = Field(False, description="Send text-only version")
    leadId: Optional[int] = Field(None, description="Lead ID for personalization")
    
    class Config:
        json_schema_extra = {
            "example": {
                "emailId": 1234,
                "emailAddress": "test@example.com",
                "textOnly": False
            }
        }


class MarketoActivityQuery(BaseModel):
    """Model for querying Marketo lead activities."""
    leadId: int = Field(..., description="Lead ID to query activities for")
    activityTypeIds: Optional[List[int]] = Field(None, description="Activity type IDs to filter")
    batchSize: Optional[int] = Field(100, description="Batch size for pagination")
    nextPageToken: Optional[str] = Field(None, description="Pagination token")
    
    class Config:
        json_schema_extra = {
            "example": {
                "leadId": 1234,
                "batchSize": 100,
                "activityTypeIds": [1, 2, 3]
            }
        }


class MarketoListOperation(BaseModel):
    """Model for Marketo list operations."""
    listId: int = Field(..., description="List ID for the operation")
    leadIds: List[int] = Field(..., description="Array of lead IDs to add/remove")
    
    class Config:
        json_schema_extra = {
            "example": {
                "listId": 567,
                "leadIds": [1234, 5678, 9012]
            }
        }


class MarketoResponse(BaseModel):
    """Generic Marketo API response model."""
    status: str = Field(..., description="Operation status")
    success: bool = Field(..., description="Whether the operation succeeded")
    result: Optional[Any] = Field(None, description="Operation result data")
    errors: Optional[List[Dict[str, Any]]] = Field(None, description="Error messages if any")
    
    class Config:
        json_schema_extra = {
            "example": {
                "status": "success",
                "success": True,
                "result": {"id": 1234}
            }
        }