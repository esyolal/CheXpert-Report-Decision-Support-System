"""
GPU Availability Check Script
"""
import sys
import torch

def check_gpu():
    """Check GPU availability and print information"""
    print("="*60)
    print("GPU AVAILABILITY CHECK")
    print("="*60)
    
    print(f"\nPyTorch Version: {torch.__version__}")
    print(f"CUDA Available: {torch.cuda.is_available()}")
    
    if torch.cuda.is_available():
        print(f"CUDA Version: {torch.version.cuda}")
        print(f"cuDNN Version: {torch.backends.cudnn.version()}")
        print(f"Number of GPUs: {torch.cuda.device_count()}")
        
        for i in range(torch.cuda.device_count()):
            print(f"\nGPU {i}:")
            print(f"  Name: {torch.cuda.get_device_name(i)}")
            print(f"  Memory: {torch.cuda.get_device_properties(i).total_memory / 1024**3:.2f} GB")
            print(f"  Compute Capability: {torch.cuda.get_device_properties(i).major}.{torch.cuda.get_device_properties(i).minor}")
        
        # Test GPU
        print("\n" + "="*60)
        print("GPU TEST")
        print("="*60)
        try:
            x = torch.randn(1000, 1000).cuda()
            y = torch.randn(1000, 1000).cuda()
            z = torch.matmul(x, y)
            print("✓ GPU computation test: SUCCESS")
            print(f"  Result shape: {z.shape}")
            del x, y, z
            torch.cuda.empty_cache()
        except Exception as e:
            print(f"✗ GPU computation test: FAILED")
            print(f"  Error: {e}")
    else:
        print("\n⚠ WARNING: CUDA not available. Training will use CPU (very slow).")
        print("  To use GPU, install CUDA-enabled PyTorch:")
        print("  pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118")
    
    print("\n" + "="*60)

if __name__ == "__main__":
    check_gpu()




