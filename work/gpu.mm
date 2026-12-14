#import <Metal/Metal.h>
#import <Foundation/Foundation.h>
#include <cstdio>
#include <vector>
#include <sys/mman.h>
#include <fcntl.h>
#include <sys/stat.h>
#include <unistd.h>
static id<MTLDevice> dev;
static id<MTLCommandQueue> queue;
static id<MTLComputePipelineState> geo, finish;
static id<MTLTexture> earth[6], stage, vec, path, labels, photos, render;
static int w,h;
static id<MTLTexture> tex(int width,int height,MTLPixelFormat format, bool mips=false, int layers=1){
    auto d=[MTLTextureDescriptor texture2DDescriptorWithPixelFormat:format width:width height:height mipmapped:mips];
    if(layers>1){d.textureType=MTLTextureType2DArray; d.arrayLength=layers;}
    d.storageMode=MTLStorageModeShared;
    d.usage=MTLTextureUsageShaderRead|MTLTextureUsageShaderWrite;
    return [dev newTextureWithDescriptor:d];
}
static void mip(id<MTLTexture> t){
    auto b=[queue commandBuffer]; auto e=[b blitCommandEncoder];
    [e generateMipmapsForTexture:t];[e endEncoding];[b commit];[b waitUntilCompleted];
}
extern "C" int setup(int width,int height,int count){
@autoreleasepool{
    w=width;h=height;dev=MTLCreateSystemDefaultDevice();
    if(!dev)return 0;
    queue=[dev newCommandQueue];
    NSError *err=nil;
    NSString *src=[NSString stringWithContentsOfFile:@"globe.metal" encoding:NSUTF8StringEncoding error:&err];
    auto lib=[dev newLibraryWithSource:src options:nil error:&err];
    if(!lib){NSLog(@"%@",err);return 0;}
    geo=[dev newComputePipelineStateWithFunction:[lib newFunctionWithName:@"globe"] error:&err];
    finish=[dev newComputePipelineStateWithFunction:[lib newFunctionWithName:@"finish"] error:&err];
    if(!geo||!finish){NSLog(@"%@",err);return 0;}
    NSString *names[] = {@"world",@"europe",@"america",@"clouds",@"bathy",@"borders"};
    for(int i=0;i<6;i++){
        NSString *file=[@"art/" stringByAppendingFormat:@"%@.bin",names[i]];
        int fd=open(file.fileSystemRepresentation,O_RDONLY); if(fd<0)return 0;
        struct stat st; fstat(fd,&st);
        void *p=mmap(nullptr,st.st_size,PROT_READ,MAP_PRIVATE,fd,0);
        int *head=(int*)p;
        int x=head[0],y=head[1],ch=head[2];
        earth[i]=tex(x,y,ch==4?MTLPixelFormatRGBA8Unorm:MTLPixelFormatR8Unorm,true);
        [earth[i] replaceRegion:MTLRegionMake2D(0,0,x,y) mipmapLevel:0 withBytes:head+3 bytesPerRow:x*ch];
        munmap(p,st.st_size);close(fd);mip(earth[i]);
    }
    stage=tex(w,h,MTLPixelFormatRGBA8Unorm);vec=tex(w,h,MTLPixelFormatRG16Float);
    path=tex(w,h,MTLPixelFormatRGBA8Unorm);labels=tex(w,h,MTLPixelFormatRGBA8Unorm);
    render=tex(w,h,MTLPixelFormatRGBA8Unorm);
    photos=tex(1280,1280,MTLPixelFormatRGBA8Unorm,true,count);
    return 1;
}}
extern "C" void upload(int i,void *data,int n){
@autoreleasepool{
    [photos replaceRegion:MTLRegionMake2D(0,0,1280,1280) mipmapLevel:0 slice:i withBytes:data bytesPerRow:1280*4 bytesPerImage:1280*1280*4];
    if(i==n-1)mip(photos);
}}
static void apply(id<MTLCommandBuffer> b,id<MTLComputePipelineState> fn,id<MTLTexture> __strong *t,int n, float*params){
    auto enc=[b computeCommandEncoder];
    [enc setComputePipelineState:fn];
    for(int i=0;i<n;i++)[enc setTexture:t[i] atIndex:i];
    [enc setBytes:params length:2048 atIndex:0];
    [enc dispatchThreads:MTLSizeMake(w,h,1) threadsPerThreadgroup:MTLSizeMake(16,16,1)];
    [enc endEncoding];
}
extern "C" void frame(float *params,void *lines,void *hud,void *out){
@autoreleasepool{
    [path replaceRegion:MTLRegionMake2D(0,0,w,h) mipmapLevel:0 withBytes:lines bytesPerRow:w*4];
    [labels replaceRegion:MTLRegionMake2D(0,0,w,h) mipmapLevel:0 withBytes:hud bytesPerRow:w*4];
    auto b=[queue commandBuffer];
    id<MTLTexture> t1[]={earth[0],earth[1],earth[2],earth[3],earth[4],earth[5],path,stage,vec};
    id<MTLTexture> t2[]={stage,vec,photos,labels,earth[3],render};
    apply(b,geo,t1,9,params);apply(b,finish,t2,6,params);
    [b commit];[b waitUntilCompleted];
    if(b.error){NSLog(@"%@",b.error);abort();}
    [render getBytes:out bytesPerRow:w*4 fromRegion:MTLRegionMake2D(0,0,w,h) mipmapLevel:0];
}}
