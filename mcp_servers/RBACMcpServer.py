import os
from fastmcp import FastMCP
from google.cloud import resourcemanager_v3
from dotenv import load_dotenv

# Force the script to read the local .env to capture GOOGLE_APPLICATION_CREDENTIALS
load_dotenv()

# Initialize the server
mcp = FastMCP("GCP_IAM_Agent")

# Hardcoded the fallback project to your hackathon project
PROJECT_ID = os.getenv("GCP_PROJECT_ID", "agentic-interview-prep-493006")
PROJECT_PATH = f"projects/{PROJECT_ID}"

# Initialize the Google Cloud Client
client = resourcemanager_v3.ProjectsClient()

# --- TOOL 1: Audit GCP User Access ---
@mcp.tool()
def audit_gcp_user_access(user_email: str) -> dict:
    """
    Looks up a user's current IAM roles within the Google Cloud Project.
    Always run this to check current permissions before making changes.
    """
    member_string = f"user:{user_email.lower()}"
    
    try:
        # Fetch the live IAM Policy from Google Cloud
        policy = client.get_iam_policy(request={"resource": PROJECT_PATH})
        
        user_roles = []
        # Search the policy bindings for the user
        for binding in policy.bindings:
            if member_string in binding.members:
                user_roles.append(binding.role)
                
        if not user_roles:
            return {"status": "User found, but has no roles assigned in this project."}
            
        return {
            "user": user_email,
            "project": PROJECT_ID,
            "assigned_gcp_roles": user_roles
        }
        
    except Exception as e:
        return {"error": f"Failed to fetch IAM policy from GCP: {str(e)}"}

# --- TOOL 2: Assign a New GCP Role ---
@mcp.tool()
def assign_gcp_role(user_email: str, gcp_role: str, justification: str) -> dict:
    """
    Grants a new Google Cloud IAM role (e.g., 'roles/viewer', 'roles/storage.objectAdmin') 
    to a user in the project. Requires a justification for auditing.
    """
    member_string = f"user:{user_email.lower()}"
    
    # GCP Roles must start with 'roles/'
    if not gcp_role.startswith("roles/"):
        gcp_role = f"roles/{gcp_role}"
        
    try:
        # Step 1: Get the current policy
        policy = client.get_iam_policy(request={"resource": PROJECT_PATH})
        
        # Step 2: Check if the binding for this role already exists
        role_exists = False
        for binding in policy.bindings:
            if binding.role == gcp_role:
                role_exists = True
                if member_string not in binding.members:
                    binding.members.append(member_string)
                else:
                    return {"status": f"User already has the role {gcp_role}."}
                break
                
        # Step 3: If the role binding doesn't exist at all, create a new one
        if not role_exists:
            policy.bindings.append(
                resourcemanager_v3.Binding(role=gcp_role, members=[member_string])
            )
            
        # Step 4: Push the updated policy back to Google Cloud
        client.set_iam_policy(request={"resource": PROJECT_PATH, "policy": policy})
        
        print(f"[AUDIT] Granted {gcp_role} to {user_email}. Reason: {justification}")
        
        return {
            "status": "Success",
            "message": f"Successfully granted {gcp_role} to {user_email} in project {PROJECT_ID}."
        }
        
    except Exception as e:
        return {"error": f"Failed to update IAM policy: {str(e)}"}

# --- TOOL 3: List All Project Roles ---
@mcp.tool()
def list_all_roles() -> dict:
    """
    Scans the entire Google Cloud Project and returns a master list of all 
    assigned IAM roles and the members/users currently attached to them.
    """
    try:
        policy = client.get_iam_policy(request={"resource": PROJECT_PATH})
        roles_summary = {}
        
        for binding in policy.bindings:
            roles_summary[binding.role] = list(binding.members)
            
        return {
            "project": PROJECT_ID,
            "total_roles_found": len(roles_summary),
            "iam_bindings": roles_summary
        }
    except Exception as e:
        return {"error": f"Failed to massively list IAM roles: {str(e)}"}

if __name__ == "__main__":
    print(f"Starting GCP IAM Agent Server for project: {PROJECT_ID}...")
    mcp.run(transport="stdio")